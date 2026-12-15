import streamlit as st
from utils.theme import room
from utils.banner import banner
from utils.ai_engine import recommendations, detect_anomalies, answer, chat_accuracy
st.set_page_config(page_title="AI Advisor",page_icon="💡",layout="wide")
with room("title", "white"):
 banner("AI Energy-Saving Advisor","Local machine-learning classification and household-based rules; no generative AI.","banner_advisor.webp",alt="AI Energy-Saving Advisor")
apps=st.session_state["appliances"]; history=st.session_state["history"]; rate=st.session_state["rate"]; forecast=st.session_state["forecast"]
chat=st.session_state.setdefault("chat",[])

# label, question it fills in, icon, background, text colour
IDEAS=[
 ("Biggest use","Which appliance uses the most electricity?",":material/bolt:","#fff3dc","#8a5300"),
 ("Next bill","How much is my next month bill?",":material/calendar_month:","#e3eeff","#0b4a8b"),
 ("Latest bill","What is my latest bill?",":material/receipt_long:","#e6f6ee","#146c43"),
 ("Saving tips","How can I save electricity?",":material/savings:","#e6f6ee","#146c43"),
 ("Unusual bills","Is my bill unusual?",":material/warning:","#fff3dc","#8a5300"),
 ("Upgrades","Should I replace my aircon?",":material/upgrade:","#e3eeff","#0b4a8b"),
]

def fill(text):
 st.session_state["ask_box"]=text

def ask():
 question=st.session_state.get("ask_box","").strip()
 if question:
  chat.extend([{"role":"user","content":question},{"role":"assistant","content":answer(question,apps,history,rate,forecast,st.session_state.get("tou_bands", []))}])
  st.session_state["ask_box"]=""

chips="".join(f".stApp .st-key-idea_{i} button{{background:{bg} !important;border:0 !important}}.stApp .st-key-idea_{i} button,.stApp .st-key-idea_{i} button *{{color:{fg} !important}}" for i,(_,_,_,bg,fg) in enumerate(IDEAS))
with room("chat", "blue"):
 st.markdown("<style>.stApp .st-key-ask_card{background:#fff;border-radius:22px;padding:1.6rem 1.8rem;box-shadow:0 10px 28px #143c8c14}.kw-ask-head{display:flex;align-items:center;gap:1rem}.kw-ask-icon{width:56px;height:56px;flex:none;border-radius:16px;background:#e3eeff;display:grid;place-items:center;font-size:1.6rem}.kw-ask-head b{font-size:1.2rem;color:#0b1b3a}.kw-ask-head span{display:block;color:#5d6b80}"+chips+"</style>",unsafe_allow_html=True)
 st.subheader("Ask KuryenteWise")
 st.caption('Ask about your own electricity use, like "Which appliance uses the most?"')
 with st.container(key="ask_card"):
  st.markdown('<div class="kw-ask-head"><div class="kw-ask-icon">💬</div><div><b>Your question</b><span>Type it in English, Tagalog or Bisaya, or tap one of the ideas below.</span></div></div>',unsafe_allow_html=True)
  st.text_input("Your question",key="ask_box",max_chars=500,placeholder="How much is my next month bill?")
  with st.container(horizontal=True):
   for i,(label,text,icon,_,_) in enumerate(IDEAS):
    st.button(label,key=f"idea_{i}",icon=icon,on_click=fill,args=(text,))
  st.button("Ask",key="ask_go",type="primary",icon=":material/send:",on_click=ask)
 # newest question and answer first
 for start in range(len(chat)-2,-1,-2):
  for item in chat[start:start+2]:
   with st.chat_message(item["role"]): st.markdown(item["content"])
 st.caption(f"Intent model: TF-IDF character n-grams + Logistic Regression · 3-fold cross-validated accuracy: {chat_accuracy():.0%}.")
 if chat and st.button("Clear chat"): st.session_state["chat"]=[]; st.rerun()
with room("actions", "white"):
 if not apps: st.info("Add appliances on Home to personalize advice.")
 else:
  st.subheader("Ranked saving actions"); st.dataframe(recommendations(apps,rate),hide_index=True,use_container_width=True)
 if apps:
  from utils.catalog import upgrade_options
  options=upgrade_options(apps,rate)
  st.subheader("Upgrade options from DOE energy labels")
  if options:
   import pandas as pd
   st.dataframe(pd.DataFrame([{"Appliance":o["appliance"],"Labelled model":f"{o['brand']} {o['model']}","DOE label":o["control_no"],"Estimated saving kWh/month":o["saved_kwh"],"Estimated saving PHP/month":o["saved_php"]} for o in options]),hide_index=True,use_container_width=True)
   st.caption("Estimates from DOE Philippine Energy Label data and your own hours. No store price is assumed. Enter the extra purchase cost to estimate payback.")
   for i, option in enumerate(options):
    extra = st.number_input(f"Extra price to upgrade {option['appliance']} (PHP; check the store)", min_value=0.0, value=0.0, key=f"upgrade_extra_{i}")
    if extra > 0 and option["saved_php"] > 0:
     st.caption(f"Estimated payback: {extra/option['saved_php']:.1f} months at this usage and rate.")
  else: st.info("No clearly better labelled model found for your current appliances.")
 if history:
  from utils.benchmarks import peer_comparison
  import numpy as np
  usage=float(np.mean([float(r["kwh"])*30/float(r.get("days",30)) for r in history])); peer=peer_comparison(usage)
  if peer: st.info(f"Your average is {usage:.0f} kWh per 30 days: higher than {peer['percentile']}% of {peer['n']} surveyed Cebu households (median {peer['median_kwh']:.0f} kWh). {peer['note']}")
with room("checks", "blue"):
 st.subheader("Bill checks")
 checks=detect_anomalies(history,apps,rate)
 if checks:
  for item in checks: st.warning(item)
 else: st.success("No anomaly checks were triggered by the current entries.")
