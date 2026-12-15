"""User-scoped household persistence through the authenticated Supabase client."""
import streamlit as st

from utils.auth import get_client


def _account_client(user_id):
    if not user_id or user_id != st.session_state.get("user_id"):
        raise ValueError("Sign in before accessing a household.")
    return get_client()


def load_profile(user_id):
    """Read one household. The database determines ownership from the signed token."""
    return _account_client(user_id).rpc("kw_load_household", {}).execute().data


def save_profile(user_id, rate, appliances, history, tou_bands=None):
    """Persist a household in one transaction. Works before the TOU migration if no bands are set."""
    client = _account_client(user_id)
    params = {"p_rate": float(rate), "p_appliances": appliances, "p_history": history}
    try:
        client.rpc("kw_save_household", {**params, "p_tou_bands": tou_bands or []}).execute()
    except Exception as error:
        if tou_bands or getattr(error, "code", None) != "PGRST202":  # PGRST202: function not found
            raise
        client.rpc("kw_save_household", params).execute()
