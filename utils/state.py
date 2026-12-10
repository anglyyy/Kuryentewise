"""Shared session state so all pages see the same data, with authenticated Supabase persistence."""
import csv
import json
from copy import deepcopy
from pathlib import Path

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

INTERVIEW_RATE = DEFAULT_RATE_PER_KWH
INTERVIEW_BILL_NOTE = (
    f"Interview kWh figures were self-reported. Peso bills for interview entries are "
    f"estimated at PHP {INTERVIEW_RATE:.2f}/kWh, not collected bill amounts."
)
INTERVIEW_REFERENCE = (
    "Joanah / Angelie Opon, household respondent (interview, 2026). "
    "The interview dataset contains nine self-reported monthly electricity readings across "
    "three households, spanning February–November 2026. House 1 covers February–April, "
    "House 2 covers September–November, and House 3 covers June–August. "
    "Only monthly kWh figures were collected during the interview. Peso bills for these "
    "samples are estimated at ₱13.20/kWh using bill = round(kWh × 13.2, 2). "
    "The three interviewed households are used strictly as sample/validation cases, "
    "not as training data. The prediction model remains trained on synthetic data."
)


def _read_sample_households():
    households = {}
    path = Path(__file__).resolve().parents[1] / "data" / "household_interviews.csv"
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            kwh = float(row["kwh"])
            households.setdefault(row["house"], []).append({
                "month": int(row["month"]), "kwh": kwh,
                "bill": round(kwh * INTERVIEW_RATE, 2),
                "year": int(row["year"]), "source": row["source"],
                "bill_estimated": True, "bill_rate": INTERVIEW_RATE,
            })
    for history in households.values():
        history.sort(key=lambda row: (row["year"], row["month"]))
    return households


SAMPLE_HOUSEHOLDS = _read_sample_households()


def history_bill_basis(row):
    """Keep estimates distinguishable from bills entered by the user."""
    if row.get("bill_estimated"):
        return f"Estimated at PHP {row['bill_rate']:.2f}/kWh"
    return "Entered"


def _clear_outputs():
    for key in ("predicted_kwh", "ai_tips", "ai_tips_source", "chat"):
        st.session_state.pop(key, None)


def load_sample_household(house):
    """Preview interview data in this tab without overwriting the saved household."""
    history = deepcopy(SAMPLE_HOUSEHOLDS[house])
    if "_sample_previous_state" not in st.session_state:
        st.session_state["_sample_previous_state"] = {
            key: deepcopy(st.session_state.get(key))
            for key in ("appliances", "history", "rate", "history_metadata")
        }
    st.session_state["appliances"] = []  # No appliance inventory was collected.
    st.session_state["history"] = history
    st.session_state["rate"] = INTERVIEW_RATE
    st.session_state["history_metadata"] = {
        "house": house, "year": history[0]["year"], "source": history[0]["source"],
        "bills_estimated": True, "bill_rate": INTERVIEW_RATE,
    }
    _clear_outputs()


def restore_household():
    previous = st.session_state.pop("_sample_previous_state", None)
    if previous is not None:
        st.session_state.update(previous)
        _clear_outputs()


def clear_household():
    st.session_state["appliances"], st.session_state["history"] = [], []
    st.session_state["history_metadata"] = None
    _clear_outputs()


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
    st.session_state.pop("_sample_previous_state", None)
    st.session_state["history_metadata"] = None
    st.session_state["appliances"] = data.get("appliances", [])
    st.session_state["history"] = data.get("history", [])
    st.session_state["rate"] = float(data.get("rate", DEFAULT_RATE_PER_KWH))
    st.session_state["_household_owner"] = user_id
    st.session_state["_saved_snapshot"] = _snapshot()


def load_demo():
    st.session_state["appliances"] = [dict(a) for a in DEMO_APPLIANCES]
    st.session_state["history"] = [dict(h) for h in DEMO_HISTORY]
    st.session_state["rate"] = DEFAULT_RATE_PER_KWH
    st.session_state["history_metadata"] = None
    _clear_outputs()


def _snapshot():
    return json.dumps(
        [st.session_state["rate"], st.session_state["appliances"], st.session_state["history"]],
        sort_keys=True,
    )


def autosave():
    # The database stores entered bills only; interview provenance stays with this tab's preview.
    if "_sample_previous_state" in st.session_state:
        return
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
