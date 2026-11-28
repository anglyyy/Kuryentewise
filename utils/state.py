"""Shared session state so all pages see the same data, plus optional Supabase persistence."""
import json
import re
import uuid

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
DEMO_HISTORY = [  # (month number, kWh, bill in PHP)
    {"month": 5, "kwh": 240.0, "bill": 3180.0},
    {"month": 6, "kwh": 228.0, "bill": 3020.0},
    {"month": 7, "kwh": 215.0, "bill": 2850.0},
    {"month": 8, "kwh": 210.0, "bill": 2790.0},
    {"month": 9, "kwh": 205.0, "bill": 2720.0},
    {"month": 10, "kwh": 198.0, "bill": 2630.0},
]


def init_state():
    st.session_state.setdefault("appliances", [])
    st.session_state.setdefault("history", [])
    st.session_state.setdefault("rate", DEFAULT_RATE_PER_KWH)


def load_demo():
    st.session_state["appliances"] = [dict(a) for a in DEMO_APPLIANCES]
    st.session_state["history"] = [dict(h) for h in DEMO_HISTORY]
    st.session_state["rate"] = 13.2


# ---------------- persistence (Supabase) ----------------
def _clean_code(raw: str) -> str:
    return re.sub(r"[^a-z0-9_-]", "", (raw or "").lower().strip())[:30]


def _snapshot() -> str:
    return json.dumps({"rate": round(float(st.session_state["rate"]), 4),
                       "appliances": st.session_state["appliances"],
                       "history": st.session_state["history"]}, sort_keys=True, default=str)


def _switch_profile(code: str, fresh_start: bool = False):
    previous = st.session_state.get("profile", "")
    st.session_state["profile"] = code
    st.session_state["_snap"] = None
    st.session_state["db_error"] = ""
    if code:
        st.query_params["profile"] = code
    elif "profile" in st.query_params:
        del st.query_params["profile"]
    if not code:
        return
    try:
        data = db.load_profile(code)
    except Exception as e:
        st.session_state["db_error"] = f"Could not load ({type(e).__name__})"
        return
    if data:
        st.session_state["appliances"] = data["appliances"]
        st.session_state["history"] = data["history"]
        st.session_state["rate"] = data["rate"]
        st.session_state["_snap"] = _snapshot()
    elif previous and fresh_start:  # typed a brand-new code in the profile box: start clean
        st.session_state["appliances"], st.session_state["history"] = [], []


def auto_profile():
    """No button needed: each visitor gets an automatic profile code kept in the page link (?profile=...).
    Data is saved under it, and opening the same link later brings the data back.
    Switching pages drops the code from the link, so the code is also kept in the session and put back."""
    if not db.db_enabled():
        return
    code = _clean_code(st.query_params.get("profile", "")) or st.session_state.get("profile", "")
    if not code:
        code = "kw-" + uuid.uuid4().hex[:8]
    if st.query_params.get("profile", "") != code:
        st.query_params["profile"] = code
    st.session_state["profile_input"] = code
    if code != st.session_state.get("profile", ""):
        _switch_profile(code)


def profile_popover():
    """Small profile button (top right). The user types a profile code; data is saved under that code."""
    st.session_state.setdefault("profile_input", st.query_params.get("profile", ""))
    shown = _clean_code(st.session_state.get("profile_input", ""))
    _, right = st.columns([5, 1.3])
    with right:
        with st.popover(f"👤 {shown}" if shown else "👤 Profile", use_container_width=True):
            st.markdown("**Your profile**")
            if not db.db_enabled():
                st.caption("Database not connected. Your data lasts only for this browser session.")
                return
            raw = st.text_input("Profile code", key="profile_input", placeholder="e.g. my-house-cebu",
                                help="A nickname so your data is saved and can be opened again. "
                                     "Use a nickname, not your real name.")
            code = _clean_code(raw)
            if code != st.session_state.get("profile", ""):
                _switch_profile(code, fresh_start=True)
            if st.session_state.get("db_error"):
                st.error(st.session_state["db_error"])
            elif code:
                st.caption(f"Saving automatically as **{code}**. Use the same code next time to get your data back.")
            else:
                st.caption("Type a profile code to save your appliances and bills.")


def autosave():
    """Save to Supabase when something changed. Safe to call on every run."""
    code = st.session_state.get("profile", "")
    if not code or not db.db_enabled():
        return
    snap = _snapshot()
    if snap == st.session_state.get("_snap"):
        return
    # do not create an empty profile row for visitors who have not entered anything yet
    if not st.session_state["appliances"] and not st.session_state["history"] and st.session_state.get("_snap") is None:
        return
    try:
        db.save_profile(code, st.session_state["rate"], st.session_state["appliances"],
                        st.session_state["history"])
        st.session_state["_snap"] = snap
        st.session_state["db_error"] = ""
    except Exception as e:
        st.session_state["db_error"] = f"Could not save ({type(e).__name__}). Check your Supabase keys and tables."