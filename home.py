import streamlit as st
from utils.appliances import COMMON_APPLIANCES
from utils.estimator import build_table, total_kwh
from utils.state import (INTERVIEW_BILL_NOTE, SAMPLE_HOUSEHOLDS, clear_household,
                         load_demo, load_sample_household, restore_household)
from utils.theme import STRETCH, landing_hero, feature_cards, appliance_tiles


apps = st.session_state["appliances"]
rate = st.session_state["rate"]
if apps:
    k = total_kwh(apps)
    landing_hero(k, k * rate, rate, len(apps))
else:
    landing_hero()
feature_cards()

top = st.columns([1, 2, 1])
if top[0].button("Load Demo Data", type="primary", **STRETCH):
    load_demo()
    st.rerun()
with top[1]:
    sample = st.selectbox("Sample household", list(SAMPLE_HOUSEHOLDS),
                          help="Interview readings from 2026; peso bills are estimated.")
    if st.button("Load Sample Household", **STRETCH):
        load_sample_household(sample)
        st.rerun()
if top[2].button("Clear All", **STRETCH):
    clear_household()
    st.rerun()

if "_sample_previous_state" in st.session_state:
    st.caption("Sample session: changes stay in this tab. Return to your household to resume autosave.")
    if st.button("Return to My Household"):
        restore_household()
        st.rerun()
metadata = st.session_state.get("history_metadata")
if metadata:
    st.info(f"{metadata['house']} · {metadata['year']} interview sample. {INTERVIEW_BILL_NOTE}")
    st.caption(f"Source: {metadata['source']}. Open History or Report in the bottom menu.")

st.session_state["rate"] = st.number_input("Electricity rate (PHP per kWh) — check your latest bill",
                                          min_value=1.0, value=float(st.session_state["rate"]), step=0.1)

st.subheader("1. Add your appliances")
with st.form("add_appliance", clear_on_submit=True):
    c = st.columns([3, 1.3, 1, 1.3, 1.3])
    name = c[0].selectbox("Appliance", list(COMMON_APPLIANCES) + ["Other (custom)"])
    custom = c[0].text_input("Custom name (if Other)")
    watts = c[1].number_input("Watts (leave 0 = default)", min_value=0, value=0)
    qty = c[2].number_input("Qty", min_value=1, value=1)
    hours = c[3].number_input("Hours/day", min_value=0.0, max_value=24.0, value=4.0, step=0.5)
    c[4].write("")
    submitted = c[4].form_submit_button("Add", **STRETCH)
    if submitted:
        label = custom.strip() if name.startswith("Other") and custom.strip() else name
        w = watts or COMMON_APPLIANCES.get(name, 100)
        st.session_state["appliances"].append({"name": label, "watts": w, "qty": int(qty), "hours": float(hours)})
        st.rerun()

apps = st.session_state["appliances"]
if not apps:
    st.info("No appliances yet. Add one above or tap **Load Demo Data**.")
    st.stop()

rate = st.session_state["rate"]
table = build_table(apps, rate)
appliance_tiles(table)
with st.expander("See full table"):
    st.dataframe(table, hide_index=True, **STRETCH)
rm = st.selectbox("Remove an appliance", ["—"] + [a["name"] for a in apps])
if rm != "—":
    st.session_state["appliances"].remove(next(a for a in apps if a["name"] == rm))
    st.rerun()

st.subheader("2. Estimated monthly bill")
kwh = total_kwh(apps)
m = st.columns(3)
m[0].metric("Estimated usage", f"{kwh:,.1f} kWh")
m[1].metric("Estimated bill", f"PHP {kwh * rate:,.2f}")
m[2].metric("Biggest consumer", table.sort_values("kWh/month").iloc[-1]["Appliance"])
st.caption("Formula: kWh = (watts x qty x hours/day x 30) / 1000; Bill = kWh x rate. "
           "Open **History** in the bottom menu to add past bills.")
