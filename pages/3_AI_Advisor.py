import streamlit as st
from utils.state import init_state
from utils.theme import inject_css, hero
from utils.estimator import build_table, total_kwh
from utils.ai_advisor import get_tips, chat_reply

st.set_page_config(page_title="AI Advisor", page_icon="💡", layout="wide")
init_state()
inject_css()
hero("AI Energy-Saving Advisor", "Personalized tips to cut your kuryente.")

apps = st.session_state["appliances"]
if not apps:
    st.info("Add appliances on the home page, or load the demo data.")
    st.stop()

rate = st.session_state["rate"]
table = build_table(apps, rate)
pred = st.session_state.get("predicted_kwh", total_kwh(apps))

lang = st.radio("Language", ["English", "Cebuano (Bisaya)", "Tagalog"], horizontal=True)
if st.button("Generate tips", type="primary"):
    with st.spinner("Thinking..."):
        tips, source = get_tips(table, rate, pred, lang)
    st.session_state["ai_tips"], st.session_state["ai_tips_source"] = tips, source

if st.session_state.get("ai_tips"):
    st.markdown(st.session_state["ai_tips"])
    st.caption(f"Source: {st.session_state['ai_tips_source']}")

st.divider()
st.subheader("💬 Ask KuryenteWise")
st.caption("Type a question below, e.g. \"How can I lower my aircon cost?\" or \"Magkano ang bill next month?\"")
chat = st.session_state.setdefault("chat", [])
for m in chat:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
question = st.chat_input("Ask about your bill, appliances, or saving tips...")
if question:
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer, source = chat_reply(question, table, rate, pred, chat, lang)
        st.markdown(answer)
        st.caption(f"Source: {source}")
    chat += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
if chat and st.button("Clear chat"):
    st.session_state["chat"] = []
    st.rerun()

st.info("Want to test changes like \"aircon 2 hours less per day\"? Open **What If Simulator** in the sidebar. "
        "To save your tips in a file, open **Report**.")
