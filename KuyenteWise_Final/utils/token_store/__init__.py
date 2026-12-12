"""Tiny Streamlit component that keeps the sign-in token in this browser's localStorage."""
from pathlib import Path

import streamlit.components.v1 as components

_component = components.declare_component("kw_token_store", path=str(Path(__file__).parent))


def browser_token(action, token=""):
    """action is "get", "set" or "clear". Returns None until the browser has answered."""
    return _component(action=action, token=token, key="kw_token_store", default=None)
