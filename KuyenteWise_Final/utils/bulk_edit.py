"""Edit many appliances at once. Changes stay in a draft until Save."""
import pandas as pd
import streamlit as st

from utils.appliances import COMMON_APPLIANCES
from utils.estimator import appliance_kwh

LIMITS = {"watts": (1, 10000), "hours": (0, 24), "qty": (1, 99)}
ACTIONS = {"Set hours for selected": "hours", "Set quantity for selected": "qty",
           "Change watts to X% of current": "percent", "Reset to default watts": "reset"}


def validate(apps):
    errors = []
    for n, app in enumerate(apps, 1):
        if not str(app.get("name") or "").strip():
            errors.append(f"Row {n}: enter a name.")
        for field, (low, high) in LIMITS.items():
            value = app.get(field)
            if value is None or pd.isna(value) or not low <= value <= high or (field == "qty" and value != int(value)):
                errors.append(f"Row {n}: {field} must be from {low} to {high}.")
    return errors


def apply_bulk(apps, selected, action, value=None):
    """Return a new list with only the selected rows changed."""
    result = [dict(a) for a in apps]
    for i in selected:
        app = result[i]
        if action in ("hours", "qty"):
            app[action] = value
        elif action == "percent":
            app["watts"] = round(app["watts"] * value / 100, 1)
        elif action == "reset":
            app["watts"] = COMMON_APPLIANCES.get(app["name"], app["watts"])
    return result


def _set_draft(draft, selected):
    s = st.session_state
    s["bulk_draft"], s["bulk_selected"] = draft, selected
    s["bulk_version"] = s.get("bulk_version", 0) + 1


def _on_edit(key):
    draft = [dict(a) for a in st.session_state["bulk_draft"]]
    selected = set(st.session_state["bulk_selected"])
    for row, changes in st.session_state[key]["edited_rows"].items():
        for column, value in changes.items():
            if column == "select":
                selected.add(row) if value else selected.discard(row)
            else:
                draft[row][column] = value
    _set_draft(draft, sorted(selected))


def _bulk():
    s = st.session_state
    action = ACTIONS[s["bulk_action"]]
    value = None if action == "reset" else s["bulk_value"]
    if not s["bulk_selected"]:
        s["bulk_message"] = "Tick at least one row first."
        return
    draft = apply_bulk(s["bulk_draft"], s["bulk_selected"], action, value)
    errors = validate(draft)
    s["bulk_message"] = " ".join(errors) or None
    if not errors:
        _set_draft(draft, s["bulk_selected"])


def _save():
    s = st.session_state
    errors = validate(s["bulk_draft"])
    s["bulk_message"] = " ".join(errors) or None
    if not errors:
        s["appliances"] = [{**a, "name": a["name"].strip(), "qty": int(a["qty"])} for a in s["bulk_draft"]]


def render_bulk_edit():
    s = st.session_state
    apps = s["appliances"]
    if s.get("bulk_base") != apps:  # the list changed elsewhere: start a fresh draft
        s["bulk_base"] = [dict(a) for a in apps]
        _set_draft([dict(a) for a in apps], [])
    with st.expander("Edit many at once"):
        table = pd.DataFrame([{
            "select": i in s["bulk_selected"], **{k: a.get(k) for k in ("name", "watts", "qty", "hours")},
            "kwh": round(appliance_kwh(a.get("watts") or 0, a.get("qty") or 0, a.get("hours") or 0, name=str(a.get("name"))), 2),
        } for i, a in enumerate(s["bulk_draft"])])
        table["php"] = (table["kwh"] * s["rate"]).round(2)
        key = f"bulk_table_{s['bulk_version']}"
        st.data_editor(table, key=key, on_change=_on_edit, args=(key,), hide_index=True, num_rows="fixed",
                       disabled=["kwh", "php"], column_config={
                           "select": "Select", "name": "Name", "watts": "Watts", "qty": "Qty", "hours": "Hours/day",
                           "kwh": "Est. kWh/month", "php": "Est. PHP/month"})
        st.caption(f"Estimates: 30 days at PHP {s['rate']:.2f}/kWh. Refrigerators count 42% of plugged-in hours.")
        left, middle, right = st.columns([2, 1, 1], vertical_alignment="bottom")
        action = left.selectbox("Bulk action", list(ACTIONS), key="bulk_action")
        middle.number_input("Value", min_value=0.0, value=4.0, key="bulk_value", disabled=ACTIONS[action] == "reset")
        right.button("Apply to selected", on_click=_bulk)
        if s.get("bulk_message"):
            st.error(s["bulk_message"])
        st.button("Save changes", type="primary", on_click=_save, disabled=s["bulk_draft"] == apps)
