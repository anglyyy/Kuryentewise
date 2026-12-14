import streamlit as st

from utils.appliance_picker import appliance_picker, center_title, heading_with_remove
from utils.appliances import COMMON_APPLIANCES
from utils.estimator import build_table, total_kwh
from utils.state import load_demo
from utils.theme import STRETCH, summary_card, room

# Filled at the end of the page, so it always shows the latest rate and appliances.
with room("summary", "white"):
    summary = st.empty()

with room("add", "blue"):
    center_title("Add appliance")
    with st.form("add_appliance", clear_on_submit=True):
        first = st.columns(2)
        name = first[0].selectbox("Appliance", list(COMMON_APPLIANCES) + ["Other (custom)"])
        custom_name = first[1].text_input("Custom name (only for Other)", max_chars=50)
        columns = st.columns(4, vertical_alignment="bottom")
        watts = columns[0].number_input("Watts", min_value=0, max_value=10000, value=0,
                                        help="Leave at 0 to use the typical wattage.")
        quantity = columns[1].number_input("Quantity", min_value=1, max_value=50, value=1)
        hours = columns[2].number_input("Hours/day", min_value=0.0, max_value=24.0, value=4.0, step=0.5)
        submitted = columns[3].form_submit_button("Add", type="primary", **STRETCH)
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

with room("list", "white"):
    apps = st.session_state["appliances"]
    heading_with_remove()
    if not apps:
        st.info("No appliances yet. Add one above, or load the demo data below.")
    else:
        tiles = st.container()

with room("rate", "blue"):
    center_title("Rate and data", caps=True)
    controls = st.columns([2, 1, 1], vertical_alignment="bottom")
    st.session_state["rate"] = controls[0].number_input(
        "Electricity rate (PHP per kWh)", min_value=1.0, max_value=100.0,
        value=float(st.session_state["rate"]), step=0.1,
    )
    if controls[1].button("Load Demo Data", **STRETCH):
        if st.session_state["appliances"] or st.session_state["history"]:
            st.session_state["confirm_demo"] = True
        else:
            load_demo()
            st.rerun()
    if controls[2].button("Clear All", **STRETCH):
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

with room("data", "white"):
    with st.expander("Sample data: load a surveyed household or a DOE-labelled model"):
        from utils.catalog import appliance_from_label, search_models
        from utils.state import load_surveyed_household, surveyed_households
        survey = surveyed_households()
        if survey is not None:
            st.markdown("**Surveyed Cebu households** (22 households; reliability shown)")
            labels = {f"{r.household_id} - {r.data_type} ({r.reliability} reliability)": r.household_id for r in survey.itertuples()}
            pick = st.selectbox("Household", list(labels), key="survey_pick")
            replace_ok = st.checkbox("Replace my current appliances and bills", key="survey_replace",
                                     value=not (st.session_state["appliances"] or st.session_state["history"]))
            if st.button("Load this household", disabled=not replace_ok, key="survey_load"):
                load_surveyed_household(labels[pick])
                st.rerun()
        st.markdown("**Add a DOE-labelled model**")
        kind = st.selectbox("Type", ["aircons", "refrigerators", "fans"], key="label_kind")
        query = st.text_input("Search brand or model", key="label_query")
        found = search_models(kind, query)
        if found.empty:
            st.caption("No labelled model matches. Try a shorter search.")
        else:
            names = {f"{r.brand} {r.model} - {r.monthly_kwh:g} kWh/month on label": i for i, r in found.iterrows()}
            chosen = found.loc[names[st.selectbox("Model", list(names), key="label_model")]]
            c1, c2 = st.columns(2)
            label_qty = c1.number_input("Quantity", 1, 50, 1, key="label_qty")
            label_hours = c2.number_input("Hours/day", 0.0, 24.0, 8.0, 0.5, key="label_hours", disabled=kind == "refrigerators")
            if st.button("Add this model", key="label_add"):
                st.session_state["appliances"].append(appliance_from_label(chosen, label_qty, label_hours))
                st.rerun()
            st.caption("Source: DOE Philippine Energy Label list. Label kWh come from standard test conditions.")

    if not apps:
        with summary:
            summary_card(0.0, st.session_state["rate"], 0, "None yet")
        st.stop()

    table = build_table(apps, st.session_state["rate"])
    with tiles:
        appliance_picker(table)
    with st.expander("See full table"):
        st.dataframe(table, hide_index=True, **STRETCH)
    with summary:
        summary_card(total_kwh(apps), st.session_state["rate"], len(apps),
                     table.sort_values("kWh/month").iloc[-1]["Appliance"])
    st.caption("Estimate uses 30 days. Bill = kWh × your rate. Add billed readings in History for forecasting.")
