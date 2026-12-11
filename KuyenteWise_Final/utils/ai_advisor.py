import streamlit as st
from utils.theme import hero
from utils.ai_engine import recommendations, detect_anomalies, answer, chat_accuracy
st.set_page_config(page_title="AI Advisor",page_icon="💡",layout="wide")
hero("AI Energy-Saving Advisor","Local machine-learning classification and household-based rules; no generative AI.")
apps=st.session_state["appliances"]; history=st.session_state["history"]; rate=st.session_state["rate"]; forecast=st.session_state["forecast"]
if not apps: st.info("Add appliances on Home to personalize advice.")
else:
 st.subheader("Ranked saving actions"); st.dataframe(recommendations(apps,rate),hide_index=True,use_container_width=True)
st.subheader("Bill checks")
checks=detect_anomalies(history,apps,rate)
if checks:
 for item in checks: st.warning(item)
else: st.success("No anomaly checks were triggered by the current entries.")
st.subheader("Ask KuryenteWise")
st.caption("English, Tagalog and Cebuano intents use character n-grams, then answers are calculated from your data.")
chat=st.session_state.setdefault("chat",[])
for item in chat:
 with st.chat_message(item["role"]): st.markdown(item["content"])
question=st.chat_input("Ask about biggest use, ref, ac, latest bill, forecast, savings, anomalies, or total...", max_chars=500)
if question:
 response=answer(question,apps,history,rate,forecast); chat.extend([{"role":"user","content":question},{"role":"assistant","content":response}]); st.rerun()
st.caption(f"Intent model: TF-IDF character n-grams + Logistic Regression · 3-fold cross-validated accuracy: {chat_accuracy():.0%}.")
if chat and st.button("Clear chat"): st.session_state["chat"]=[]; st.rerun()