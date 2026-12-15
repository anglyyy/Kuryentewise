import streamlit as st
import pandas as pd

from utils.appliance_picker import appliance_picker, center_title, heading_with_remove
from utils.appliances import COMMON_APPLIANCES
from utils.estimator import build_table, total_kwh
from utils.state import load_demo
from utils.theme import STRETCH, summary_card, room
from utils.bulk_edit import totals, validate_appliances
from utils.state import import_guest_data
from utils.catalog import load, appliance_from_label

def _request_demo_confirmation():
    if st.session_state.get("appliances") or st.session_state.get("history"):
        st.session_state["confirm_demo"] = True
    else:
        load_demo()

def _add_appliance():
    """Runs when Add is pressed. Checks the inputs, saves the appliance, then clears the form."""
    s = st.session_state
    name = s["add_name"]
    is_custom = name.startswith("Other")
    custom = (s.get("add_custom") or "").strip()
    watts = int(s.get("add_watts") or 0)
    if is_custom and not custom:
        s["add_error"] = "Enter the appliance name in the Custom name box before adding."
        return
    if is_custom and not watts:
        s["add_error"] = "Enter the wattage for your custom appliance. Check its label or manual for the watts (W)."
        return
    s["appliances"].append({
        "name": custom if is_custom else name,
        "watts": watts or COMMON_APPLIANCES[name],
        "qty": int(s["add_qty"]),
        "hours": float(s["add_hours"]),
    })
    s["add_error"] = None
    s["add_name"] = list(COMMON_APPLIANCES)[0]
    s["add_custom"], s["add_watts"], s["add_qty"], s["add_hours"] = "", 0, 1, 4.0


# Filled at the end of the page, so it always shows the latest rate and appliances.
with room("summary", "white"):
    summary = st.empty()

with room("add", "blue"):
    for key, default in (("add_watts", 0), ("add_qty", 1), ("add_hours", 4.0)):
        st.session_state.setdefault(key, default)
    center_title("Add appliance")
    with st.container(key="add_card"):
        first = st.columns(2)
        name = first[0].selectbox("Appliance", list(COMMON_APPLIANCES) + ["Other (custom)"], key="add_name")
        is_custom = name.startswith("Other")
        if is_custom:  # the name box only appears for "Other (custom)"
            first[1].text_input("Custom name (required for Other)", max_chars=50, key="add_custom",
                                placeholder="e.g. Electric griddle")
        columns = st.columns(4, vertical_alignment="bottom")
        columns[0].number_input(
            "Watts", min_value=0, max_value=10000, key="add_watts",
            help="Enter the watts from the label or manual." if is_custom
            else f"Leave at 0 to use the typical {COMMON_APPLIANCES[name]:,} W.")
        columns[1].number_input("Quantity", min_value=1, max_value=50, key="add_qty")
        columns[2].number_input("Hours/day", min_value=0.0, max_value=24.0, step=0.5, key="add_hours")
        columns[3].button("Add", type="primary", on_click=_add_appliance, **STRETCH)
        if st.session_state.get("add_error"):
            st.error(st.session_state["add_error"])
    with st.expander("Add a DOE-labeled product"):
        product_kind = st.selectbox("Catalog", ["aircons", "refrigerators", "fans"])
        products = load(product_kind)
        if not products.empty:
            labels = products.apply(lambda r: f"{r.brand} {r.model} · {r.capacity:g} {r.capacity_unit}", axis=1)
            product_index = st.selectbox("Product", products.index, format_func=lambda i: labels.loc[i])
            qty = st.number_input("Product quantity", 1, 99, 1, key="catalog_qty")
            hours = st.number_input("Use hours/day", 0.0, 24.0, 4.0, key="catalog_hours")
            if st.button("Add product"):
                st.session_state["appliances"].append(appliance_from_label(products.loc[product_index], int(qty), float(hours)))
                st.rerun()

with room("list", "white"):
    apps = st.session_state["appliances"]
    if st.session_state.get("guest_import_pending"):
        st.info("Your guest appliances and bills are ready to import into this account.")
        if st.button("Import guest data", type="primary"):
            import_guest_data()
            st.rerun()
    heading_with_remove()
    if not apps:
        st.info("No appliances yet. Add one above, or load the demo data below.")
    else:
        tiles = st.container()
        live = totals(apps, float(st.session_state["rate"]))
        edit_df = pd.DataFrame([{"name": a["name"], "watts": a["watts"], "qty": a["qty"],
                                 "hours": a["hours"], "kWh/month": live[i]["kwh_month"],
                                 "PHP/month": live[i]["php_month"]} for i, a in enumerate(apps)])
        edited = st.data_editor(edit_df, key="bulk_appliance_editor", num_rows="fixed", hide_index=True,
            column_config={"name": st.column_config.TextColumn("Name", required=True),
                           "watts": st.column_config.NumberColumn("Watts", min_value=1, max_value=10000),
                           "qty": st.column_config.NumberColumn("Qty", min_value=1, max_value=99, step=1),
                           "hours": st.column_config.NumberColumn("Hours/day", min_value=0, max_value=24),
                           "kWh/month": st.column_config.NumberColumn("Estimated kWh/month", disabled=True),
                           "PHP/month": st.column_config.NumberColumn("Estimated PHP/month", disabled=True)},
            **STRETCH)
        candidate, errors = validate_appliances(edited[["name", "watts", "qty", "hours"]].to_dict("records"))
        if errors:
            for error in errors: st.error(error)
        else:
            candidate = [{**apps[i], **row} for i, row in enumerate(candidate)]
        if not errors and candidate != apps:
            st.session_state["appliances"] = candidate
            st.rerun()

with room("rate", "blue"):
    center_title("Rate and data", caps=True)
    controls = st.columns([2, 1, 1], vertical_alignment="bottom")
    st.session_state["rate"] = controls[0].number_input(
        "Electricity rate (PHP per kWh)", min_value=1.0, max_value=100.0,
        value=float(st.session_state["rate"]), step=0.1,
    )
    controls[1].button("Load Demo Data", on_click=_request_demo_confirmation, **STRETCH)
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
    if not apps:
        with summary:
            summary_card(0.0, st.session_state["rate"], 0, "None yet")
        st.stop()

    table = build_table(apps, st.session_state["rate"])
    with tiles:
        appliance_picker(table)
    with summary:
        summary_card(total_kwh(apps), st.session_state["rate"], len(apps),
                     table.sort_values("kWh/month").iloc[-1]["Appliance"])
    st.caption("Estimate uses 30 days. Bill = kWh × your rate. Add billed readings in History for forecasting.")