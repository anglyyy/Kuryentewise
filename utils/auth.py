"""Email/password authentication using one Supabase client per Streamlit session."""
import base64
import json
import re
from pathlib import Path

import streamlit as st
from supabase import ClientOptions, create_client

from utils.theme import STRETCH, inject_auth_css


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


def get_client():
    if "_account_client" not in st.session_state:
        try:
            url = st.secrets.get("SUPABASE_URL", "").strip()
            key = st.secrets.get("SUPABASE_KEY", "").strip()
        except (FileNotFoundError, AttributeError):
            url, key = "", ""
        if not url or "YOUR-" in url or not _public_key(key):
            raise AuthConfigurationError("Set SUPABASE_URL and a Supabase publishable or anon SUPABASE_KEY in Streamlit secrets.")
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
    remembered_email = st.session_state.get("_remembered_email", "")
    try:
        client = st.session_state.get("_account_client")
        if client:
            client.auth.sign_out({"scope": "local"})
    except Exception:
        pass
    finally:
        st.session_state.clear()
        if remembered_email:
            st.session_state["_remembered_email"] = remembered_email


def get_current_user():
    if not st.session_state.get("auth_session"):
        return None
    try:
        session = get_client().auth.get_session()
    except Exception as exc:
        if getattr(exc, "status", None) in (400, 401, 403):
            st.session_state.clear()
            return None
        st.error("We couldn’t check your session. Your changes are still in this tab.")
        st.button("Retry")
        st.button("Log out", on_click=sign_out)
        st.stop()
    if session is None or str(session.user.id) != st.session_state.get("user_id"):
        st.session_state.clear()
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


def _auth_heading(title, subtitle):
    logo = Path(__file__).resolve().parents[1] / "assets" / "logo.svg"
    encoded_logo = base64.b64encode(logo.read_bytes()).decode("ascii")
    st.markdown(
        f'<div class="kw-auth-brand"><img src="data:image/svg+xml;base64,{encoded_logo}" '
        'alt="KuryenteWise"></div>'
        f'<h1 class="kw-auth-heading">{title}</h1>'
        f'<p class="kw-auth-subtitle">{subtitle}</p>',
        unsafe_allow_html=True,
    )


def _account_form(register):
    _auth_heading(
        "Create Account" if register else "Welcome Back",
        "Sign up to get started" if register else "Sign in to continue",
    )
    remembered_email = st.session_state.get("_remembered_email", "")
    with st.form("register" if register else "login", clear_on_submit=True):
        name = st.text_input(
            "Full name", placeholder="Full name", autocomplete="name",
            icon=":material/person:", label_visibility="collapsed",
        ) if register else ""
        email = st.text_input(
            "Email", value="" if register else remembered_email,
            placeholder="Email address", autocomplete="email",
            icon=":material/mail:", label_visibility="collapsed",
        )
        password = st.text_input(
            "Password", type="password", placeholder="Password",
            autocomplete="new-password" if register else "current-password",
            icon=":material/lock:", label_visibility="collapsed",
        )
        confirmation = st.text_input(
            "Confirm password", type="password", placeholder="Confirm password",
            autocomplete="new-password", icon=":material/lock:",
            label_visibility="collapsed",
        ) if register else ""
        submitted = st.form_submit_button(
            "Create account →" if register else "Login →", type="primary", **STRETCH,
        )
        remember_email, forgot = False, False
        if not register:
            with st.container(key="kw_auth_options"):
                remember_column, forgot_column = st.columns([1, 1])
                remember_email = remember_column.checkbox(
                    "Remember me", value=bool(remembered_email),
                    help="Remembers your email after logout in this tab. A browser refresh clears it.",
                )
                forgot = forgot_column.form_submit_button("Forgot password?")
    if forgot:
        st.session_state["_recovery_email"] = email.strip()
        st.session_state["_auth_recovery"] = "request"
        st.rerun()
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
            if not register:
                st.session_state["_remembered_email"] = email.strip() if remember_email else ""
            st.rerun()
        elif register:
            st.success("Check your inbox for a confirmation link. If you already have an account, use Log in.")
        else:
            st.error("Sign-in was unsuccessful. Please try again.")


def _recovery_form():
    """Verify a recovery email code before allowing a password update."""
    stage = st.session_state["_auth_recovery"]
    _auth_heading("Reset Password", "Let's get you back in")
    try:
        enabled = st.secrets.get("PASSWORD_RESET_ENABLED", False) is True
    except FileNotFoundError:
        enabled = False
    if not enabled:
        st.info("Password reset is being set up. Please contact the app owner for help accessing your account.")
    elif stage == "request":
        st.caption("Enter your account email and we'll send a password reset code.")
        with st.form("request_reset", clear_on_submit=True):
            email = st.text_input(
                "Email", value=st.session_state.get("_recovery_email", ""),
                placeholder="Email address", autocomplete="email",
                icon=":material/mail:", label_visibility="collapsed",
            )
            submitted = st.form_submit_button("Send reset code →", type="primary", **STRETCH)
        if submitted:
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()):
                st.error("Enter a valid email address.")
            else:
                try:
                    get_client().auth.reset_password_for_email(email.strip())
                except Exception as exc:
                    st.error(_auth_error(exc))
                else:
                    st.session_state["_recovery_email"] = email.strip()
                    st.session_state["_auth_recovery"] = "verify"
                    st.rerun()
    elif stage == "verify":
        st.success("If an account matches that email, a reset code is on its way. Check your inbox and spam folder.")
        with st.form("verify_reset", clear_on_submit=True):
            code = st.text_input(
                "Reset code", placeholder="Code from your email",
                autocomplete="one-time-code", icon=":material/key:",
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("Verify code →", type="primary", **STRETCH)
        if submitted:
            if not code.strip():
                st.error("Enter the reset code from your email.")
            else:
                try:
                    result = get_client().auth.verify_otp({
                        "email": st.session_state["_recovery_email"],
                        "token": code.strip(), "type": "recovery",
                    })
                    if result.session is None:
                        raise ValueError("Recovery session unavailable")
                except Exception:
                    st.error("That code is invalid or has expired. Check the code or request a new one.")
                else:
                    st.session_state["_auth_recovery"] = "update"
                    st.rerun()
        if st.button("Send a new code", key="kw_resend_reset"):
            st.session_state["_auth_recovery"] = "request"
            st.rerun()
    elif stage == "update":
        st.caption("Choose a new password with at least 8 characters.")
        with st.form("update_password", clear_on_submit=True):
            password = st.text_input(
                "New password", type="password", placeholder="New password",
                autocomplete="new-password", icon=":material/lock:",
                label_visibility="collapsed",
            )
            confirmation = st.text_input(
                "Confirm password", type="password", placeholder="Confirm password",
                autocomplete="new-password", icon=":material/lock:",
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("Update password →", type="primary", **STRETCH)
        if submitted:
            if len(password) < 8:
                st.error("Enter a password with at least 8 characters.")
            elif password != confirmation:
                st.error("The two passwords must match.")
            else:
                try:
                    get_client().auth.update_user({"password": password})
                except Exception as exc:
                    st.error(_auth_error(exc))
                else:
                    sign_out()
                    st.session_state["_auth_notice"] = "Your password has been updated. Log in with your new password."
                    st.rerun()
    if st.button("← Back to Log in", key="kw_back_to_login"):
        sign_out()
        st.rerun()


def require_login():
    if "profile" in st.query_params:
        del st.query_params["profile"]
    if not st.session_state.get("_auth_recovery"):
        user = get_current_user()
        if user:
            return user
    inject_auth_css()
    with st.container(key="kw_auth_card"):
        if st.session_state.get("_auth_recovery"):
            _recovery_form()
        else:
            login, register = st.tabs(["Log in", "Sign up"])
            with login:
                notice = st.session_state.pop("_auth_notice", "")
                if notice:
                    st.success(notice)
                _account_form(False)
            with register:
                _account_form(True)
    st.markdown(
        '<p class="kw-auth-footer">KuryenteWise · Know your bill before it arrives</p>',
        unsafe_allow_html=True,
    )
    st.stop()
