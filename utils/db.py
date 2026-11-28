"""Supabase (PostgreSQL) storage for appliance profiles and bill history.

The app still works without a database: if SUPABASE_URL / SUPABASE_KEY are missing or
the connection fails, data simply stays in the browser session.
"""
from datetime import datetime, timezone

import streamlit as st


def _secret(key: str) -> str:
    try:
        return str(st.secrets.get(key, "") or "")
    except Exception:
        return ""


@st.cache_resource(show_spinner=False)
def _make_client(url: str, key: str):
    from supabase import create_client
    return create_client(url, key)


def get_client():
    url, key = _secret("SUPABASE_URL"), _secret("SUPABASE_KEY")
    if not url or not key or url.startswith("https://YOUR") or key.startswith("YOUR_"):
        return None
    try:
        return _make_client(url, key)
    except Exception:
        return None


def db_enabled() -> bool:
    return get_client() is not None


def _num(x):
    v = float(x)
    return int(v) if v.is_integer() else v


def load_profile(code: str, client=None):
    """Return {"rate", "appliances", "history"} for this profile code, or None if it does not exist."""
    c = client or get_client()
    row = c.table("profiles").select("code,rate").eq("code", code).execute().data
    if not row:
        return None
    apps = c.table("appliances").select("name,watts,qty,hours").eq("profile_code", code).order("id").execute().data
    hist = c.table("bill_history").select("month,kwh,bill").eq("profile_code", code).order("position").execute().data
    return {
        "rate": float(row[0]["rate"]),
        "appliances": [{"name": a["name"], "watts": _num(a["watts"]), "qty": int(a["qty"]),
                        "hours": float(a["hours"])} for a in apps],
        "history": [{"month": int(h["month"]), "kwh": float(h["kwh"]), "bill": float(h["bill"])} for h in hist],
    }


def save_profile(code: str, rate: float, appliances: list, history: list, client=None) -> None:
    """Replace everything stored for this profile code with the current data."""
    c = client or get_client()
    c.table("profiles").upsert({"code": code, "rate": float(rate),
                                "updated_at": datetime.now(timezone.utc).isoformat()}).execute()
    c.table("appliances").delete().eq("profile_code", code).execute()
    if appliances:
        c.table("appliances").insert([
            {"profile_code": code, "name": a["name"], "watts": a["watts"], "qty": int(a["qty"]),
             "hours": float(a["hours"])} for a in appliances]).execute()
    c.table("bill_history").delete().eq("profile_code", code).execute()
    if history:
        c.table("bill_history").insert([
            {"profile_code": code, "month": int(h["month"]), "kwh": float(h["kwh"]), "bill": float(h["bill"]),
             "position": i} for i, h in enumerate(history)]).execute()
