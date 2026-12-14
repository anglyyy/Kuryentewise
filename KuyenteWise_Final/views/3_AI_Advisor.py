import streamlit as st
import pandas as pd
from utils.theme import room
from utils.banner import banner
from utils.ai_engine import recommendations, detect_anomalies, answer, chat_accuracy
st.set_page_config(page_title="AI Advisor",page_icon="💡",layout="wide")
with room("title", "white"):
 banner("AI Energy-Saving Advisor","Local machine-learning classification and household-based rules; no generative AI.","banner_advisor.webp",img_w=560,alt="A light bulb and the words save energy")
with room("actions", "blue"):
 apps=st.session_state["appliances"]; history=st.session_state["history"]; rate=st.session_state["rate"]; forecast=st.session_state["forecast"]
 if not apps: st.info("Add appliances on Home to personalize advice.")
 else:
  st.subheader("Ranked saving actions"); st.dataframe(pd.DataFrame(recommendations(apps,rate)).rename(columns={"appliance":"Appliance","action":"Action","saved_kwh":"Saves kWh/month","saved_php":"Saves PHP/month"}),hide_index=True,use_container_width=True)
 if apps:
  from utils.catalog import upgrade_options
  options=upgrade_options(apps,rate)
  st.subheader("Upgrade options from DOE energy labels")
  if options:
   st.dataframe(pd.DataFrame([{"Appliance":o["appliance"],"Labelled model":f"{o['brand']} {o['model']}","DOE label":o["control_no"],"Saves kWh/month":o["saved_kwh"],"Saves PHP/month":o["saved_php"]} for o in options]),hide_index=True,use_container_width=True)
   st.caption("Estimates from DOE Philippine Energy Label data and your own hours. Check price and payback before buying.")
  else: st.info("No clearly better labelled model found for your current appliances.")
 if history:
  from utils.benchmarks import peer_comparison
  import numpy as np
  usage=float(np.mean([float(r["kwh"])*30/float(r.get("days",30)) for r in history])); peer=peer_comparison(usage)
  if peer: st.info(f"Your average is {usage:.0f} kWh per 30 days: higher than {peer['percentile']}% of {peer['n']} surveyed Cebu households (median {peer['median_kwh']:.0f} kWh). {peer['note']}")
with room("checks", "white"):
 st.subheader("Bill checks")
 checks=detect_anomalies(history,apps,rate)
 if checks:
  for item in checks: st.warning(item)
 else: st.success("No anomaly checks were triggered by the current entries.")
with room("chat", "blue"):
 st.subheader("Ask KuryenteWise")
 st.caption("English, Tagalog and Cebuano intents use character n-grams, then answers are calculated from your data.")
 chat=st.session_state.setdefault("chat",[])
 for item in chat:
  with st.chat_message(item["role"]): st.markdown(item["content"])
question=st.chat_input("Ask about your biggest use, refrigerator, aircon, forecast, savings, anomalies or total...", max_chars=500)
if question:
 response=answer(question,apps,history,rate,forecast); chat.extend([{"role":"user","content":question},{"role":"assistant","content":response}]); st.rerun()
with room("chat_note", "blue"):
 st.caption(f"Intent model: TF-IDF character n-grams + Logistic Regression · 3-fold cross-validated accuracy: {chat_accuracy():.0%}.")
 if chat and st.button("Clear chat"): st.session_state["chat"]=[]; st.rerun()
