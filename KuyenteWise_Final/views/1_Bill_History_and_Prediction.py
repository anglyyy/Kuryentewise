import base64
from pathlib import Path
import streamlit as st
import plotly.graph_objects as go
from utils.theme import STRETCH, style_fig, room
from models.predictor import real_data_check
st.set_page_config(page_title="Bill History & Prediction",page_icon="📈",layout="wide")
MONTHS=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
with room("title", "white"):
 st.markdown("<style>@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&display=swap');.kw-banner-bill{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,440px);align-items:center;background:linear-gradient(120deg,#e3eeff,#f7faff);border-radius:28px;overflow:hidden}.kw-banner-bill .txt{padding:2rem 2.2rem}.stApp .kw-banner-bill .big{font-family:'DM Serif Display',Georgia,serif !important;font-size:clamp(2rem,4.5vw,3.4rem);line-height:1.1;color:#0b1b3a}.kw-banner-bill p{margin:.8rem 0 0;color:#4a5878;font-size:1.05rem}.kw-banner-bill img{width:100%;height:340px;object-fit:cover;object-position:center 40%;display:block}@media(max-width:700px){.kw-banner-bill{grid-template-columns:1fr}.kw-banner-bill img{height:220px}}</style>",unsafe_allow_html=True)
 photo=base64.b64encode((Path(__file__).resolve().parents[1]/"assets"/"bill_banner.jpg").read_bytes()).decode()
 st.markdown('<div class="kw-banner-bill"><div class="txt"><div class="big">Bill History &amp; Prediction</div><p>Log bills with their billing days and review the shared household forecast.</p></div>'
             f'<img src="data:image/jpeg;base64,{photo}" alt="Paying a bill with a card"></div>',unsafe_allow_html=True)
with room("form", "blue"):
 with st.form("add_hist",clear_on_submit=True):
  c=st.columns(5); year=c[0].number_input("Year",min_value=2000,max_value=2100,value=2026); month=c[1].selectbox("Month",range(1,13),format_func=lambda i:MONTHS[i-1]); days=c[2].number_input("Billing days",25,35,30); kwh=c[3].number_input("kWh used",min_value=.1,max_value=100000.0,value=200.0); bill=c[4].number_input("Bill PHP",min_value=0.0,max_value=10000000.0,value=2600.0)
  if st.form_submit_button("Add or update bill",**STRETCH):
   replaced=any((int(x.get("year",year)),int(x["month"]))==(int(year),int(month)) for x in st.session_state["history"])
   st.session_state["bill_notice"]=f"{MONTHS[int(month)-1]} {int(year)} bill {'updated' if replaced else 'added'}: {float(kwh):,.1f} kWh, PHP {float(bill):,.2f}. See the table below."
   hist=st.session_state["history"]; hist=[x for x in hist if (int(x.get("year",year)),int(x["month"]))!=(int(year),int(month))]
   hist.append({"year":int(year),"month":int(month),"days":int(days),"kwh":float(kwh),"bill":float(bill)})
   st.session_state["history"]=sorted(hist,key=lambda x:(x["year"],x["month"])); st.rerun()
 notice=st.session_state.pop("bill_notice",None)
 if notice: st.success(notice,icon=":material/check_circle:")
with room("bills", "white"):
 hist=sorted(st.session_state["history"],key=lambda x:(int(x.get("year",2026)),int(x["month"])))
 if not hist: st.info("Add bills to see forecasts."); st.stop()
 header=st.container()
 table_key=f"bill_table_{st.session_state.get('bill_table_version',0)}"
 event=st.dataframe([{"Year":x.get("year",2026),"Month":MONTHS[x["month"]-1],"Days":x.get("days",30),"kWh":x["kwh"],"Bill (PHP)":x["bill"]} for x in hist],hide_index=True,key=table_key,on_select="rerun",selection_mode="single-row",**STRETCH)
 labels=[f"{x.get('year',2026)} {MONTHS[x['month']-1]}" for x in hist]
 picked=[i for i in event.selection.rows if i<len(hist)]
 with header:
  st.markdown("<style>@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&display=swap');.stApp .kw-bills-title{font-family:'DM Serif Display',Georgia,serif !important;font-size:2.2rem;text-align:center;margin:0}</style>",unsafe_allow_html=True)
  _,middle,right=st.columns([1,2,1],vertical_alignment="center")
  middle.markdown('<div class="kw-bills-title">Your Bills</div>',unsafe_allow_html=True)
  if right.button("Remove",icon=":material/delete:",type="primary",disabled=not picked,key="remove_bill",**STRETCH):
   del hist[picked[0]]
   st.session_state["history"]=hist
   st.session_state["bill_table_version"]=st.session_state.get("bill_table_version",0)+1
   st.rerun()
 st.caption("Tick the box beside a bill, then press Remove.")
with room("forecast", "blue"):
 f=st.session_state["forecast"]; c=st.columns(3); c[0].metric("Next month estimate",f"{f['kwh']:,.1f} kWh"); c[1].metric("Estimated bill",f"PHP {f['kwh']*st.session_state['rate']:,.2f}"); c[2].metric(f["range_label"],f"{f['low']:,.1f}–{f['high']:,.1f} kWh")
 if f.get("synthetic"): st.warning("These forecast metrics come from **simulated** training data, not real collected bills. Treat the accuracy figures as a demonstration (a small number of real surveyed rows are mixed in) until `data/collected_bills.csv` has real bills from at least five households.",icon=":material/science:")
 st.caption(f"Model: {f['method']} · Training source: {f['source']}")
 fig=go.Figure(); fig.add_scatter(x=labels,y=[x['kwh']*30/x.get('days',30) for x in hist],mode="lines+markers",name="Actual (30-day normalized)"); fig.add_scatter(x=[labels[-1],"Next bill"],y=[hist[-1]['kwh']*30/hist[-1].get('days',30),f['kwh']],mode="lines+markers",name="Forecast",line=dict(dash="dash")); fig.update_layout(height=380,yaxis_title="kWh (30-day equivalent)"); st.plotly_chart(style_fig(fig),**STRETCH)
with room("check", "white"):
 check=real_data_check()
 if check:
  st.subheader("Check against surveyed households")
  r=st.columns(3); r[0].metric("Model average error",f"{check['model_mae']:.1f} kWh"); r[1].metric("Last-bill average error",f"{check['naive_mae']:.1f} kWh"); r[2].metric("Predictions tested",check["predictions"])
  better="smaller" if check["model_mae"]<check["naive_mae"] else "not smaller"
  if check.get("loho"): st.caption(f"The model's error is {better} than simply repeating the last bill. Each of the {check['households']} surveyed households was held out in turn while the model trained on the rest, so none was tested on its own data. Readings mix utility bills, bill-chart estimates and tenant interviews, so treat this as a small early check.")
  else: st.caption(f"The model's error is {better} than simply repeating the last bill. Only {check['tested']} of {check['households']} surveyed households have enough consecutive months to test. The simulated household sizes were widened after seeing how small some surveyed homes are. Readings mix utility bills, bill-chart estimates and tenant interviews, so treat this as a small early check.")
 with st.expander("Model evaluation and walk-forward back-test"):
  st.write(f"Selected by validation MAE: **{f['method']}**")
  if f.get("metrics"): st.dataframe(f["metrics"],use_container_width=True)
  else: st.caption("A machine-learning forecast requires three consecutive billing months.")
  if f.get("backtest"):
   bt=f["backtest"]; model_mae=sum(abs(x["actual"]-x["model"]) for x in bt)/len(bt); naive_mae=sum(abs(x["actual"]-x["naive"]) for x in bt)/len(bt)
   st.write(f"Walk-forward test on your bills: model MAE {model_mae:.1f} kWh; naive last-bill MAE {naive_mae:.1f} kWh ({len(bt)} predictions).")
  else: st.caption("Add more consecutive bills to enable a walk-forward check on your own history.")