import pandas as pd
import plotly.express as px
import streamlit as st
from utils.theme import STRETCH, style_fig, PALETTE, room
from utils.banner import banner
from utils.estimator import appliance_kwh

st.set_page_config(page_title="What-If Simulator", page_icon="🎚️", layout="wide")
with room("title", "white"):
    banner("What-If Simulator", "Change daily hours (e.g. aircon 2 hours less) and see the projected bill right away.", "banner_whatif.webp", alt="A man thinking about a question")

with room("sliders", "blue"):
    apps = st.session_state["appliances"]
    if not apps:
        st.info("Add appliances on the home page, or load the demo data.")
        st.stop()

    rate = st.session_state["rate"]
    st.caption("Move the sliders to set the NEW hours per day for each appliance.")

    new_hours = []
    cols = st.columns(2)
    for i, a in enumerate(apps):
        # key includes index + name + original hours so sliders reset if the appliance list changes
        key = f"whatif_{i}_{a['name']}_{a['hours']}"
        h = cols[i % 2].slider(f"{a['name']} (now {a['hours']:g} h/day)", 0.0, 24.0,
                               float(a["hours"]), 0.5, key=key)
        new_hours.append(h)

with room("result", "white"):
    rows = []
    for a, h in zip(apps, new_hours):
        old_kwh = appliance_kwh(a["watts"], a["qty"], a["hours"], name=a["name"])
        new_kwh = appliance_kwh(a["watts"], a["qty"], h, name=a["name"])
        rows.append({"Appliance": a["name"], "old_kwh": old_kwh, "new_kwh": new_kwh,
                     "Current": old_kwh * rate, "Projected": new_kwh * rate})
    df = pd.DataFrame(rows)

    cur_bill, proj_bill = df["Current"].sum(), df["Projected"].sum()
    d_kwh = df["new_kwh"].sum() - df["old_kwh"].sum()
    d_bill = proj_bill - cur_bill
    d_pct = (d_kwh / df["old_kwh"].sum() * 100) if df["old_kwh"].sum() else 0.0
    changed = abs(d_bill) > 0.005

    m = st.columns(3)
    m[0].metric("Current bill", f"PHP {cur_bill:,.2f}")
    m[1].metric("Projected bill", f"PHP {proj_bill:,.2f}",
                delta=f"{d_bill:+,.2f} PHP" if changed else None, delta_color="inverse")
    m[2].metric("Usage change", f"{d_kwh:+,.1f} kWh",
                delta=f"{d_pct:+.1f}%" if changed else None, delta_color="inverse")

    if changed and d_bill < 0:
        st.success(f"You would save about **PHP {-d_bill:,.2f}** per month "
                   f"(PHP {-d_bill * 12:,.0f} per year).")
    elif changed:
        st.warning(f"This would add about **PHP {d_bill:,.2f}** to your monthly bill.")

    long = df.melt(id_vars="Appliance", value_vars=["Current", "Projected"],
                   var_name="Scenario", value_name="PHP / month")
    fig = px.bar(long, x="Appliance", y="PHP / month", color="Scenario", barmode="group",
                 color_discrete_sequence=PALETTE)
    fig.update_layout(height=420, xaxis_title=None, legend_title_text=None)
    st.plotly_chart(style_fig(fig), **STRETCH)
