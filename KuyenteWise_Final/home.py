import streamlit as st
import pandas as pd

from utils.appliance_picker import appliance_picker, center_title, heading_with_remove
from utils.appliances import COMMON_APPLIANCES
from utils.estimator import build_table, total_kwh
from utils.state import load_demo
from utils.theme import STRETCH, summary_card, room
from utils.bulk_edit import bulk_update, totals, validate_appliances
from utils.state import import_guest_data
from utils.tou import is_shiftable, shift_savings, hourly_profile
import plotly.graph_objects as go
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
        with st.expander("Bulk actions"):
            selected_rows = st.multiselect("Select appliances by row", list(range(1, len(apps)+1)), key="bulk_rows")
            action = st.selectbox("Action", ["Set hours for selected", "Set quantity for selected", "Multiply watts by X%", "Reset to default watts"], key="bulk_action")
            value = None
            if action == "Set hours for selected": value = st.number_input("Hours/day", 0.0, 24.0, 4.0, key="bulk_hours")
            elif action == "Set quantity for selected": value = st.number_input("Quantity", 1, 99, 1, key="bulk_qty")
            elif action == "Multiply watts by X%": value = st.number_input("Percent of current watts", 1.0, 1000.0, 100.0, key="bulk_percent")
            if st.button("Apply to selected", disabled=not selected_rows):
                kind = {"Set hours for selected": "hours", "Set quantity for selected": "qty",
                        "Multiply watts by X%": "watts_percent", "Reset to default watts": "reset"}[action]
                changed = bulk_update(apps, [i-1 for i in selected_rows], kind, value, COMMON_APPLIANCES)
                changed, errors = validate_appliances(changed)
                if errors:
                    for error in errors: st.error(error)
                else:
                    st.session_state["appliances"] = changed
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
    with st.expander("Best time to use · optional time-of-use rates"):
        st.caption("Default: flat rate, no time-of-use bands. Moving use only lowers the bill when your utility charges different rates by time.")
        bands_df = st.data_editor(pd.DataFrame(st.session_state.get("tou_bands", []), columns=["name", "start", "end", "rate"]),
            num_rows="dynamic", key="tou_bands_editor", column_config={
                "name": st.column_config.TextColumn("Band name", required=True),
                "start": st.column_config.NumberColumn("Start hour", min_value=0, max_value=23, step=1),
                "end": st.column_config.NumberColumn("End hour", min_value=0, max_value=24, step=1),
                "rate": st.column_config.NumberColumn("PHP/kWh", min_value=0.01)}, **STRETCH)
        st.session_state["tou_bands"] = bands_df.dropna().to_dict("records")
        bands = st.session_state["tou_bands"]
        for i, appliance in enumerate(st.session_state["appliances"]):
            cols = st.columns([3, 1, 1])
            default_shift = appliance.get("shiftable", is_shiftable(appliance["name"]))
            appliance["shiftable"] = cols[0].checkbox(f"{appliance['name']} · shiftable", value=default_shift, key=f"shiftable_{i}")
            appliance["start_hour"] = cols[1].number_input("Usual start hour", 0, 23, int(appliance.get("start_hour", 18)), key=f"start_hour_{i}")
        if bands:
            result_rows = []
            for appliance in st.session_state["appliances"]:
                result = shift_savings(appliance, bands, float(st.session_state["rate"]))
                if result is not None: result_rows.append({"Appliance": appliance["name"], **result})
            st.caption("Estimated savings assume the entered start time and a 30-day month.")
            if result_rows: st.dataframe(pd.DataFrame(result_rows), hide_index=True, **STRETCH)
            profile = pd.DataFrame(hourly_profile(st.session_state["appliances"], bands, st.session_state["rate"]))
            chart = go.Figure()
            for band in bands:
                start, end = float(band["start"]), float(band["end"])
                spans = [(start, end)] if start < end else [(start, 24), (0, end)]
                for lo, hi in spans:
                    chart.add_vrect(x0=lo-.5, x1=hi-.5, fillcolor="#7FB2FF", opacity=.18, line_width=0,
                                    annotation_text=f"{band['name']} · PHP {float(band['rate']):g}/kWh" if lo == start else None,
                                    annotation_position="top left")
            chart.add_bar(x=profile["hour"], y=profile["kwh"], name="Estimated kWh")
            chart.update_layout(title="Estimated use per hour · TOU bands shaded", xaxis_title="Hour of day", yaxis_title="Estimated kWh")
            st.plotly_chart(chart, **STRETCH)
        else:
            st.markdown("**Comfort and load tips**")
            st.write("Spread heavy appliances to avoid using them at the same time. Use the aircon timer, pre-cool the room, then raise the temperature. No peso savings are estimated without your utility's time-of-use rates.")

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
