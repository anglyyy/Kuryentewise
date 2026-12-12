import streamlit as st

from utils.appliances import COMMON_APPLIANCES
from utils.estimator import build_table, total_kwh
from utils.state import load_demo
from utils.theme import STRETCH, appliance_tiles, feature_cards, landing_hero

apps = st.session_state["appliances"]
rate = st.session_state["rate"]
if apps:
    usage = total_kwh(apps)
    landing_hero(usage, usage * rate, rate, len(apps))
else:
    landing_hero()
feature_cards()

actions = st.columns([1, 1, 2])
if actions[0].button("Load Demo Data", type="primary", **STRETCH):
    if st.session_state["appliances"] or st.session_state["history"]:
        st.session_state["confirm_demo"] = True
    else:
        load_demo()
        st.rerun()
if actions[1].button("Clear All", **STRETCH):
    st.session_state["confirm_clear"] = True
if st.session_state.get("confirm_demo"):
    st.warning("Demo data will replace your saved appliances, bills and rate. Continue?")
    replace, keep = st.columns(2)
    if replace.button("Yes, replace with demo data", type="primary"):
        load_demo()
        st.session_state["confirm_demo"] = False
        st.rerun()
    if keep.button("Keep my data"):
        st.session_state["confirm_demo"] = False
        st.rerun()
if st.session_state.get("confirm_clear"):
    st.warning("Clear all appliances and bills from this account?")
    yes, no = st.columns(2)
    if yes.button("Yes, clear all", type="primary"):
        st.session_state["appliances"] = []
        st.session_state["history"] = []
        st.session_state["confirm_clear"] = False
        st.rerun()
    if no.button("Cancel"):
        st.session_state["confirm_clear"] = False
        st.rerun()

st.session_state["rate"] = actions[2].number_input(
    "Electricity rate (PHP per kWh)", min_value=1.0, max_value=100.0,
    value=float(st.session_state["rate"]), step=0.1,
)
st.subheader("1. Add your appliances")
with st.form("add_appliance", clear_on_submit=True):
    columns = st.columns([3, 1.3, 1, 1.3, 1.3])
    name = columns[0].selectbox("Appliance", list(COMMON_APPLIANCES) + ["Other (custom)"])
    custom_name = columns[0].text_input("Custom name (if Other)", max_chars=50)
    watts = columns[1].number_input("Watts", min_value=0, max_value=10000, value=0)
    quantity = columns[2].number_input("Quantity", min_value=1, max_value=50, value=1)
    hours = columns[3].number_input("Hours/day", min_value=0.0, max_value=24.0, value=4.0, step=0.5)
    submitted = columns[4].form_submit_button("Add", **STRETCH)
    if submitted:
        is_custom = name.startswith("Other")
        if is_custom and not watts:
            st.error("Enter the wattage for your custom appliance. Check its label or manual for the watts (W).")
        else:
            label = custom_name.strip() if is_custom and custom_name.strip() else name
            appliance_watts = watts or COMMON_APPLIANCES[name]
            st.session_state["appliances"].append(
                {"name": label, "watts": appliance_watts, "qty": int(quantity), "hours": float(hours)}
            )
            st.rerun()

apps = st.session_state["appliances"]
if not apps:
    st.info("No appliances yet. Add one above or load the demo data.")
    st.stop()

table = build_table(apps, st.session_state["rate"])
appliance_tiles(table)
with st.expander("See full table"):
    st.dataframe(table, hide_index=True, **STRETCH)

labels = [f"{index + 1}. {appliance['name']}" for index, appliance in enumerate(apps)]
remove = st.selectbox("Select appliance to remove", ["—"] + labels)
if remove != "—":
    index = int(remove.split(".", 1)[0]) - 1
    del st.session_state["appliances"][index]
    st.rerun()

st.subheader("2. Estimated monthly bill")
usage = total_kwh(apps)
metrics = st.columns(3)
metrics[0].metric("Estimated usage", f"{usage:,.1f} kWh")
metrics[1].metric("Estimated bill", f"PHP {usage * st.session_state['rate']:,.2f}")
metrics[2].metric("Biggest consumer", table.sort_values("kWh/month").iloc[-1]["Appliance"])
st.caption("Estimate uses 30 days. Bill = kWh × your rate. Add billed readings in History for forecasting.")