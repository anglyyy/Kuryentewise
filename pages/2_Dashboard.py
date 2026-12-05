import streamlit as st
import plotly.express as px
from utils.theme import STRETCH, hero, style_fig, PALETTE
from utils.estimator import build_table
from utils.state import INTERVIEW_BILL_NOTE

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")
hero("Dashboard", "See which appliances drive your bill.")

apps = st.session_state["appliances"]
if not apps:
    st.info("Add appliances on the home page, or load the demo data.")
    st.stop()

table = build_table(apps, st.session_state["rate"])
c = st.columns(2)
bar = px.bar(table.sort_values("kWh/month"), x="kWh/month", y="Appliance", orientation="h",
             title="Consumption per appliance (kWh/month)", color_discrete_sequence=PALETTE)
c[0].plotly_chart(style_fig(bar), **STRETCH)
pie = px.pie(table, names="Appliance", values="Cost (PHP)", title="Share of monthly cost", hole=0.45,
             color_discrete_sequence=PALETTE)
c[1].plotly_chart(style_fig(pie), **STRETCH)
top = table.sort_values("Cost (PHP)", ascending=False).iloc[0]
st.success(f"**{top['Appliance']}** is your biggest cost: PHP {top['Cost (PHP)']:,.0f} per month.")

hist = st.session_state["history"]
if hist:
    MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    st.subheader("Monthly trend")
    if any(x.get("bill_estimated") for x in hist):
        st.caption(INTERVIEW_BILL_NOTE)
    labels = [MONTHS[x["month"] - 1] for x in hist]
    t = st.columns(2)
    line = px.line(x=labels, y=[x["kwh"] for x in hist], markers=True, title="Consumption per month (kWh)",
                   labels={"x": "", "y": "kWh"}, color_discrete_sequence=PALETTE)
    t[0].plotly_chart(style_fig(line), **STRETCH)
    bars = px.bar(x=labels, y=[x["bill"] for x in hist], title="Bill per month (PHP)",
                  labels={"x": "", "y": "PHP"}, color_discrete_sequence=PALETTE)
    t[1].plotly_chart(style_fig(bars), **STRETCH)
else:
    st.caption("Add bill history (or load demo data) to see the monthly trend.")
