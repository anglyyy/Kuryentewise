import streamlit as st
import plotly.express as px
from utils.theme import STRETCH, style_fig, PALETTE, room
from utils.banner import banner
from utils.estimator import build_table
from utils.ai_engine import dashboard_insights
# Distinct colours so each appliance is easy to tell apart in the donut
PIE_COLORS=["#1a6cc0","#f59e0b","#10b981","#ef4444","#8b5cf6","#06b6d4","#ec4899","#84cc16","#64748b","#f97316"]
st.set_page_config(page_title="Dashboard",page_icon="📊",layout="wide")
with room("title", "white"):
 banner("Dashboard","See appliance costs and household changes over time.","banner_dashboard.webp",alt="Charts on a laptop screen")
with room("costs", "blue"):
 apps=st.session_state["appliances"]; history=sorted(st.session_state["history"],key=lambda x:(x.get("year",2026),x["month"]))
 if apps:
  table=build_table(apps,st.session_state["rate"]); c=st.columns(2)
  bar=px.bar(table.sort_values("kWh/month"),x="kWh/month",y="Appliance",orientation="h",title="Consumption per appliance",color_discrete_sequence=PALETTE); c[0].plotly_chart(style_fig(bar),**STRETCH)
  pie=px.pie(table,names="Appliance",values="Cost (PHP)",title="Share of estimated monthly cost",hole=.45,color_discrete_sequence=PIE_COLORS); pie.update_traces(textinfo="percent",textposition="auto",sort=False); c[1].plotly_chart(style_fig(pie),**STRETCH)
  shares=table[["Appliance","Cost (PHP)"]].copy(); shares["Share (%)"]=shares["Cost (PHP)"]/max(shares["Cost (PHP)"].sum(),1)*100; st.dataframe(shares,hide_index=True,**STRETCH)
with room("trend", "white"):
 if history:
  labels=[f"{x.get('year',2026)}-{x['month']:02}" for x in history]
  fig=px.line(x=labels,y=[x['kwh']*30/x.get('days',30) for x in history],markers=True,title="Monthly kWh trend (30-day equivalent)",labels={"x":"Bill","y":"kWh"},color_discrete_sequence=PALETTE); st.plotly_chart(style_fig(fig),**STRETCH)
  st.subheader("Household insights")
  for insight in dashboard_insights(history): st.write("• "+insight)
 else: st.info("Add bills in History to see monthly trends.")
