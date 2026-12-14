"""Email/password authentication using one Supabase client per Streamlit session."""
import base64
import json
import re
from pathlib import Path

import streamlit as st
from urllib.parse import parse_qs, urlparse
from supabase import ClientOptions, create_client


class AuthConfigurationError(Exception):
    pass


def _public_key(key):
    if key.startswith("sb_publishable_"):
        return True
    try:
        _, payload, _ = key.split(".")
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return claims.get("role") == "anon"
    except (ValueError, TypeError, AttributeError):
        return False


def _credentials():
    try:
        url = st.secrets.get("SUPABASE_URL", "").strip()
        key = st.secrets.get("SUPABASE_KEY", "").strip()
    except (FileNotFoundError, AttributeError):
        url, key = "", ""
    if not url or "YOUR-" in url or not _public_key(key):
        raise AuthConfigurationError("Set SUPABASE_URL and a Supabase publishable or anon SUPABASE_KEY in Streamlit secrets.")
    return url, key


def get_client():
    if "_account_client" not in st.session_state:
        url, key = _credentials()
        try:
            # Refresh during a rerun. Each client owns its in-memory credential store.
            options = ClientOptions(auto_refresh_token=False)
            st.session_state["_account_client"] = create_client(url, key, options=options)
        except Exception:
            raise AuthConfigurationError("Check the Supabase project URL and publishable key in Streamlit secrets.") from None
    return st.session_state["_account_client"]


def _remember(session):
    if session:
        st.session_state["auth_session"] = session
        st.session_state["user_id"] = str(session.user.id)
        return session.user
    return None


def sign_up(email, password, full_name):
    result = get_client().auth.sign_up({
        "email": email.strip(), "password": password,
        "options": {"data": {"full_name": full_name.strip()}},
    })
    return _remember(result.session)


def sign_in(email, password):
    result = get_client().auth.sign_in_with_password({"email": email.strip(), "password": password})
    return _remember(result.session)


def sign_out():
    try:
        client = st.session_state.get("_account_client")
        if client:
            client.auth.sign_out({"scope": "local"})
    except Exception:
        pass
    finally:
        _end_session()


def _end_session():
    """Clear this tab and ask the browser to forget the saved sign-in."""
    st.session_state.clear()
    st.session_state["_forget"] = True


def restore_session(refresh_token):
    """Sign back in after a page refresh, using the token kept by this browser."""
    try:
        result = get_client().auth.refresh_session(refresh_token)
        return _remember(result.session)
    except Exception as exc:
        if getattr(exc, "status", None) in (400, 401, 403):
            st.session_state["_forget"] = True
        return None


def delete_account():
    """Delete the signed-in user; the database removes their household with it."""
    get_client().rpc("kw_delete_account", {}).execute()
    _end_session()


# ---------- password reset ----------
def _recovery_client():
    # Separate from the signed-in client, so a reset code never opens the app by itself.
    url, key = _credentials()
    return create_client(url, key, options=ClientOptions(auto_refresh_token=False, flow_type="implicit"))


def send_reset_email(email):
    _recovery_client().auth.reset_password_for_email(email.strip())


def reset_password(email, code_or_link, new_password):
    """Accept the emailed code, the copied reset link, or the address it opened."""
    value = code_or_link.strip()
    client = _recovery_client()
    parts = urlparse(value)
    opened = parse_qs(parts.fragment)
    if "access_token" in opened and "refresh_token" in opened:
        client.auth.set_session(opened["access_token"][0], opened["refresh_token"][0])
    elif value.lower().startswith("http"):
        query = parse_qs(parts.query)
        token = (query.get("token_hash") or query.get("token") or [""])[0]
        client.auth.verify_otp({"token_hash": token, "type": "recovery"})
    else:
        client.auth.verify_otp({"email": email.strip(), "token": value, "type": "recovery"})
    client.auth.update_user({"password": new_password})
    client.auth.sign_out({"scope": "local"})


def reset_fields():
    """The three reset steps. Used in the Forgot password pop-up and in the plain expander below."""
    st.caption("1. Enter your email and send the reset email. 2. In that email, right-click the reset link and copy its "
               "address (do not open it), or copy the code if there is one. 3. Paste it here with a new password.")
    email = st.text_input("Account email", key="reset_email")
    if st.button("Send reset email", key="reset_send"):
        try:
            send_reset_email(email)
            st.success("If that account exists, a reset email is on its way. It can take a minute.")
        except Exception as exc:
            st.error(_auth_error(exc))
    value = st.text_input("Reset link or code", key="reset_value")
    password = st.text_input("New password", type="password", key="reset_new")
    if st.button("Change password", key="reset_apply"):
        if len(password) < 8:
            st.error("Enter a password with at least 8 characters.")
        elif not value.strip():
            st.error("Paste the reset link or code from the email.")
        else:
            try:
                reset_password(email, value, password)
                st.success("Password changed. Log in with your new password.")
            except Exception as exc:
                st.error(f"Password not changed: {exc}")


def forgot_password_form():
    with st.expander("Forgot password?"):
        reset_fields()


def get_current_user():
    if not st.session_state.get("auth_session"):
        return None
    try:
        session = get_client().auth.get_session()
    except Exception as exc:
        if getattr(exc, "status", None) in (400, 401, 403):
            _end_session()
            return None
        st.error("We couldn’t check your session. Your changes are still in this tab.")
        st.button("Retry")
        st.button("Log out", on_click=sign_out)
        st.stop()
    if session is None or str(session.user.id) != st.session_state.get("user_id"):
        _end_session()
        return None
    return _remember(session)


def _auth_error(exc):
    code = getattr(exc, "code", "")
    # Older Auth responses sometimes provide only a message. Display our own text.
    message = str(exc).casefold()
    if code == "invalid_credentials" or "invalid login credentials" in message:
        return "The email or password is incorrect."
    if code in ("user_already_exists", "email_exists") or "already registered" in message:
        return "This email already has an account. Open Log in to continue."
    if code == "email_not_confirmed" or "email not confirmed" in message:
        return "Confirm your email address, then log in."
    if code in ("over_email_send_rate_limit", "over_request_rate_limit"):
        return "Too many attempts. Please wait a moment before trying again."
    if code == "signup_disabled":
        return "New signups are disabled for this project."
    if code == "weak_password":
        return "Choose a stronger password that meets this project’s password requirements."
    if isinstance(exc, AuthConfigurationError):
        return str(exc)
    return "We couldn’t complete that request. Check your connection and try again."


def _account_form(register, on_forgot=None):
    action = "Sign up" if register else "Log in"
    with st.form("register" if register else "login", clear_on_submit=True):
        name = st.text_input("Full name", autocomplete="name") if register else ""
        email = st.text_input("Email", autocomplete="email")
        password = st.text_input("Password", type="password", autocomplete="new-password" if register else "current-password")
        confirmation = st.text_input("Confirm password", type="password", autocomplete="new-password") if register else ""
        if register:
            st.caption("We store your name, email, appliances and bills only to run your account. You can delete them any time from the Account menu.")
        submitted = st.form_submit_button(action, type="primary", width="stretch")
    if not register:
        if on_forgot:
            # the landing page passes a callback that opens the separate Reset password pop-up
            st.button("Forgot password?", key="forgot_link", type="tertiary", on_click=on_forgot)
        else:
            forgot_password_form()
    if not submitted:
        return
    if register and not name.strip():
        st.error("Enter your full name.")
    elif not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()):
        st.error("Enter a valid email address.")
    elif len(password) < 8:
        st.error("Enter a password with at least 8 characters.")
    elif register and password != confirmation:
        st.error("The two passwords must match.")
    else:
        try:
            user = sign_up(email, password, name) if register else sign_in(email, password)
        except Exception as exc:
            st.error(_auth_error(exc))
            return
        if user:
            st.rerun()
        elif register:
            st.success("Check your inbox for a confirmation link. If you already have an account, use Log in.")
        else:
            st.error("Sign-in was unsuccessful. Please try again.")


def require_login():
    if "profile" in st.query_params:
        del st.query_params["profile"]
    user = get_current_user()
    if user:
        return user
    st.markdown("""
<style>
.stApp [data-testid="stMainBlockContainer"]:has(.st-key-kw_login) {
    margin: max(4.8rem, 8vh) auto 2rem !important;
    width: min(440px, calc(100% - 24px)) !important;
    max-width: 440px !important; padding: clamp(16px, 4vw, 32px) !important;
}
.st-key-kw_login [data-testid="stForm"] { box-shadow: none; }
</style>""", unsafe_allow_html=True)
    with st.container(key="kw_login"):
        logo = Path(__file__).resolve().parents[1] / "assets" / "logo.svg"
        st.image(logo.read_text(encoding="utf-8"), width=215)
        login, register = st.tabs(["Log in", "Sign up"])
        with login:
            _account_form(False)
        with register:
            _account_form(True)
    st.stop()