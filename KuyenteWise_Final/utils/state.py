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
    if st.session_state.get("guest_mode") and not st.session_state.get("user_id"):
        st.session_state.setdefault("appliances", [])
        st.session_state.setdefault("history", [])
        st.session_state.setdefault("rate", DEFAULT_RATE_PER_KWH)
        return
    if st.session_state.get("guest_mode") and st.session_state.get("user_id"):
        st.session_state["guest_appliances"] = [dict(a) for a in st.session_state.get("appliances", [])]
        st.session_state["guest_history"] = [dict(b) for b in st.session_state.get("history", [])]
        st.session_state["guest_import_pending"] = True
        st.session_state["guest_mode"] = False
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
    st.session_state["tou_bands"] = data.get("tou_bands", [])
    st.session_state["_household_owner"] = user_id
    st.session_state["_saved_snapshot"] = _snapshot()


def merge_guest_data(account_apps, account_history, guest_apps, guest_history):
    """Merge guest rows into an account, preserving account entries and unique bill months."""
    apps = [dict(a) for a in account_apps]
    known_apps = {(a.get("name"), a.get("watts"), a.get("qty"), a.get("hours")) for a in apps}
    apps.extend(dict(a) for a in guest_apps if (a.get("name"), a.get("watts"), a.get("qty"), a.get("hours")) not in known_apps)
    bills = {(int(b.get("year", 2026)), int(b["month"])): dict(b) for b in account_history}
    for bill in guest_history:
        bills.setdefault((int(bill.get("year", 2026)), int(bill["month"])), dict(bill))
    return apps, sorted(bills.values(), key=lambda b: (int(b.get("year", 2026)), int(b["month"])))


def import_guest_data():
    apps, bills = merge_guest_data(st.session_state.get("appliances", []), st.session_state.get("history", []),
                                   st.session_state.get("guest_appliances", []), st.session_state.get("guest_history", []))
    st.session_state["appliances"], st.session_state["history"] = apps, bills
    st.session_state.pop("guest_appliances", None)
    st.session_state.pop("guest_history", None)
    st.session_state.pop("guest_import_pending", None)


def load_demo():
    st.session_state["appliances"] = [dict(a) for a in DEMO_APPLIANCES]
    st.session_state["history"] = [dict(h) for h in DEMO_HISTORY]
    st.session_state["rate"] = 13.2


def _snapshot():
    return json.dumps(
        [st.session_state["rate"], st.session_state["appliances"], st.session_state["history"], st.session_state.get("tou_bands", [])],
        sort_keys=True,
    )


def autosave():
    if st.session_state.get("guest_mode"):
        return
    user_id = st.session_state.get("user_id")
    if not user_id or st.session_state.get("_household_owner") != user_id:
        return
    snapshot = _snapshot()
    if snapshot == st.session_state.get("_saved_snapshot"):
        return
    try:
        db.save_profile(user_id, st.session_state["rate"], st.session_state["appliances"], st.session_state["history"], st.session_state.get("tou_bands", []))
    except Exception:
        st.error("Your latest changes are still in this tab. Retry the save before logging out.")
        st.button("Retry save")
    else:
        st.session_state["_saved_snapshot"] = snapshot


def surveyed_households():
    """IDs of the surveyed households available as sample data."""
    import pandas as pd
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "data" / "households" / "households.csv"
    return pd.read_csv(path) if path.exists() else None


def load_surveyed_household(household_id):
    """Replace the session with one surveyed household (appliances, bills, rate)."""
    import pandas as pd
    from pathlib import Path
    folder = Path(__file__).resolve().parents[1] / "data" / "households"
    apps = pd.read_csv(folder / "household_appliances.csv")
    bills = pd.read_csv(folder / "household_bills.csv")
    apps = apps[apps.household_id == household_id]
    bills = bills[bills.household_id == household_id].sort_values(["year", "month"])
    rate = float(bills.php_per_kwh.dropna().mean()) if bills.php_per_kwh.notna().any() else DEFAULT_RATE_PER_KWH
    st.session_state["appliances"] = [{"name": str(r.appliance), "watts": float(r.watts), "qty": int(r.qty),
                                       "hours": float(r.hours_per_day)} for r in apps.itertuples()]
    st.session_state["history"] = [{"year": int(r.year), "month": int(r.month), "days": int(r.days), "kwh": float(r.kwh),
                                    "bill": float(r.bill_php) if pd.notna(r.bill_php) else round(float(r.kwh) * rate, 2)}
                                   for r in bills.itertuples()]
    st.session_state["rate"] = round(rate, 2)
