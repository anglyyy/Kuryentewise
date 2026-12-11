"""Shared session state so all pages see the same data, with authenticated Supabase persistence."""
import json

import streamlit as st
from utils import db
from utils.appliances import DEFAULT_RATE_PER_KWH

DEMO_APPLIANCES = [
    {"name": "Aircon (1.0 HP window)", "watts": 900, "qty": 1, "hours": 6},
    {"name": "Refrigerator", "watts": 150, "qty": 1, "hours": 24},
    {"name": "Electric fan (stand)", "watts": 55, "qty": 2, "hours": 8},
    {"name": "LED TV (32-43 in)", "watts": 60, "qty": 1, "hours": 5},
    {"name": "Rice cooker", "watts": 600, "qty": 1, "hours": 1},
    {"name": "Laptop", "watts": 65, "qty": 2, "hours": 6},
]
DEMO_HISTORY = [
    {"year": 2026, "month": 5, "days": 30, "kwh": 370.0, "bill": 4884.0},
    {"year": 2026, "month": 6, "days": 30, "kwh": 360.0, "bill": 4752.0},
    {"year": 2026, "month": 7, "days": 30, "kwh": 350.0, "bill": 4620.0},
    {"year": 2026, "month": 8, "days": 30, "kwh": 345.0, "bill": 4554.0},
    {"year": 2026, "month": 9, "days": 30, "kwh": 342.0, "bill": 4514.4},
    {"year": 2026, "month": 10, "days": 30, "kwh": 340.0, "bill": 4488.0},
]


def init_state():
    """Load the account before any page reads its data or attempts an autosave."""
    user_id = st.session_state["user_id"]
    if st.session_state.get("_household_owner") == user_id:
        return
    try:
        data = db.load_profile(user_id) or {}
    except Exception:
        st.error("Your household could not be loaded. Check the connection and the Supabase migration, then retry.")
        st.button("Retry")
        st.stop()
    st.session_state["appliances"] = data.get("appliances", [])
    st.session_state["history"] = sorted([{**h, "year": int(h.get("year", 2026)), "days": int(h.get("days", 30))} for h in data.get("history", [])], key=lambda h: (h["year"], h["month"]))
    st.session_state["rate"] = float(data.get("rate", DEFAULT_RATE_PER_KWH))
    st.session_state["_household_owner"] = user_id
    st.session_state["_saved_snapshot"] = _snapshot()


def load_demo():
    st.session_state["appliances"] = [dict(a) for a in DEMO_APPLIANCES]
    st.session_state["history"] = [dict(h) for h in DEMO_HISTORY]
    st.session_state["rate"] = 13.2


def _snapshot():
    return json.dumps(
        [st.session_state["rate"], st.session_state["appliances"], st.session_state["history"]],
        sort_keys=True,
    )


def autosave():
    user_id = st.session_state.get("user_id")
    if not user_id or st.session_state.get("_household_owner") != user_id:
        return
    snapshot = _snapshot()
    if snapshot == st.session_state.get("_saved_snapshot"):
        return
    try:
        db.save_profile(user_id, st.session_state["rate"], st.session_state["appliances"], st.session_state["history"])
    except Exception:
        st.error("Your latest changes are still in this tab. Retry the save before logging out.")
        st.button("Retry save")
    else:
        st.session_state["_saved_snapshot"] = snapshot
