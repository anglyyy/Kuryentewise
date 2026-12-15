import plotly.express as px
import streamlit as st

from utils.banner import banner
from utils.catalog import compare_appliances, load, price_estimate
from utils.theme import PALETTE, STRETCH, room, style_fig

st.set_page_config(page_title="Compare Appliances", page_icon="⚖️", layout="wide")
with room("title", "white"):
    banner("Compare Appliances", "Compare DOE energy-label models using your hours, rate and optional purchase prices.", "banner_whatif.webp", alt="Appliance comparison")

with room("inputs", "blue"):
    category = st.selectbox("Appliance type", ["aircons", "refrigerators", "fans"])
    data = load(category).copy()
    if data.empty:
        st.info("No clean DOE models are available for this type.")
        st.stop()
    display = data.apply(lambda r: f"{r.brand} {r.model} · {r.capacity:g} {r.capacity_unit}", axis=1)
    choice_a = st.selectbox("First model", data.index, format_func=lambda i: display.loc[i], key="compare_a")
    first = data.loc[choice_a].to_dict()
    nearby = data[(data.capacity >= float(first["capacity"]) * .8) & (data.capacity <= float(first["capacity"]) * 1.2)]
    if nearby.empty: nearby = data
    label_b = nearby.apply(lambda r: f"{r.brand} {r.model} · {r.capacity:g} {r.capacity_unit}", axis=1)
    choices_b = [i for i in nearby.index if i != choice_a] or list(nearby.index)
    choice_b = st.selectbox("Second model (similar capacity)", choices_b, format_func=lambda i: label_b.loc[i], key="compare_b")
    second = data.loc[choice_b].to_dict()
    columns = st.columns(4)
    hours = columns[0].number_input("Hours/day", 0.0, 24.0, 8.0, .5)
    rate = columns[1].number_input("PHP/kWh", 0.01, 100.0, float(st.session_state.get("rate", 13.0)), .1)
    years = columns[2].number_input("Years", 1, 30, 5)
    prices = []
    for i, model in enumerate((first, second)):
        estimate = price_estimate(category.rstrip("s"), str(model.get("subtype", model.get("product_name", ""))),
                                  str(model.get("capacity")))
        if estimate:
            if estimate["date_checked"] == "Not supplied":
                st.caption(f"Indicative estimated price, check the store · PHP {estimate['low']:,.0f}–{estimate['high']:,.0f}; user-provided guide, check date not supplied.")
            else:
                st.caption(f"Estimated price, check the store · PHP {estimate['low']:,.0f}–{estimate['high']:,.0f}; checked {estimate['date_checked']}; {estimate['source_name']}")
        else:
            st.caption("No source-backed price estimate is available. Enter a store price to compare ownership cost.")
        prices.append(st.number_input(f"{('First' if i == 0 else 'Second')} model price (PHP)", min_value=0.0, value=float(estimate["typical"]) if estimate else 0.0, key=f"price_{i}"))

with room("results", "white"):
    a, b = dict(first), dict(second)
    a["monthly_kwh"] = float(a.get("monthly_kwh", 0)); b["monthly_kwh"] = float(b.get("monthly_kwh", 0))
    result = compare_appliances(a, b, hours, rate, years, *prices)
    rows = result["items"]
    names = [f"{first['brand']} {first['model']}", f"{second['brand']} {second['model']}"]
    left, right = st.columns(2)
    left.plotly_chart(style_fig(px.bar(x=names, y=[x["kwh_month"] for x in rows], labels={"x":"Model", "y":"Estimated kWh/month"}, title="Estimated monthly use", color_discrete_sequence=PALETTE)), **STRETCH)
    right.plotly_chart(style_fig(px.bar(x=names, y=[x["cost_month"] for x in rows], labels={"x":"Model", "y":"Estimated PHP/month"}, title="Estimated monthly cost", color_discrete_sequence=PALETTE)), **STRETCH)
    if result["price_missing"] or any(p <= 0 for p in prices):
        st.info("Enter both purchase prices to compare total ownership cost and payback.")
    else:
        cumulative = []
        for name, model in zip(names, rows):
            for month in range(years * 12 + 1):
                cumulative.append({"Month": month, "Model": name, "Cumulative cost (PHP)": model["price"] + model["cost_month"] * month})
        cost_chart = px.line(cumulative, x="Month", y="Cumulative cost (PHP)", color="Model", title="Estimated cumulative cost", color_discrete_sequence=PALETTE)
        if result["breakeven_month"] is not None and 0 < result["breakeven_month"] <= years * 12:
            cost_chart.add_vline(x=result["breakeven_month"], line_dash="dash", line_color="#c43b3b",
                                 annotation_text=f"Break-even · {result['breakeven_month']:.1f} months")
        st.plotly_chart(style_fig(cost_chart), **STRETCH)
        if rows[0]["total_cost"] <= rows[1]["total_cost"]:
            st.write(f"At these assumptions, {names[0]} has the lower estimated {years}-year cost.")
        else:
            st.write(f"At these assumptions, {names[1]} has the lower estimated {years}-year cost.")
        if result["breakeven_month"] is not None and result["breakeven_month"] > 0:
            st.caption(f"Estimated break-even: {result['breakeven_month']:.1f} months ({result['breakeven_month']/12:.1f} years), based on monthly running-cost difference.")
        elif result["breakeven_month"] == 0:
            st.caption("The lower-running-cost model also has a lower purchase price; no payback wait is needed.")
        else:
            st.caption("No break-even point within this comparison: the lower-running-cost model does not recover its higher price.")
    st.caption("Assumptions: DOE label watts/monthly kWh; aircon use scales by the DOE CSPF ratio at equal capacity. Monthly use is estimated from entered hours; refrigerators use the DOE monthly label. Real use and savings vary by model, settings and home.")
