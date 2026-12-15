"""Public landing page with an engaging estimator and account pop-up."""
import base64
from pathlib import Path

import streamlit as st

from utils.appliances import COMMON_APPLIANCES, DEFAULT_RATE_PER_KWH
from utils.auth import _account_form, reset_fields
from utils.hero import hero_stage
from utils.estimator import appliance_kwh, duty_cycle
from utils.estimator_ui import render_estimator

LOGO = Path(__file__).resolve().parent / "assets" / "logo.svg"

CSS = """
<style>
.kw-hero-tag { display:inline-block; background:#E3EEFF; color:#0f5cab; font-weight:700; letter-spacing:.04em; font-size:.8rem; padding:.35rem .8rem; border-radius:999px; }
.kw-hero-title { font-size:clamp(2.2rem,5.5vw,4rem); line-height:1.05; margin:.4em 0 .3em; font-weight:800; }
.kw-hero-title span { background:linear-gradient(90deg,#1a6cc0,#2a7fd4); -webkit-background-clip:text; background-clip:text; color:transparent; }
.kw-hero-sub { font-size:1.12rem; max-width:36rem; color:#33415c; margin-bottom:1rem; }
.kw-mock { background:linear-gradient(135deg,#0f5cab,#1a6cc0 55%,#4da3ef); color:white; border-radius:24px; padding:1.3rem 1.5rem; box-shadow:0 22px 50px #0f5cab40; }
.kw-mock-top { display:flex; justify-content:space-between; font-size:.75rem; letter-spacing:.08em; opacity:.9; }
.kw-mock-top i { font-style:normal; background:#ffffff30; padding:.1rem .6rem; border-radius:999px; }
.kw-mock-big { font-size:clamp(2rem,4vw,3rem); font-weight:800; margin:.3rem 0 0; }
.kw-mock-sub { opacity:.9; font-size:.9rem; }
.kw-mock svg { width:100%; height:90px; margin:.6rem 0; }
.kw-mock-row { display:flex; gap:.6rem; }
.kw-mock-row div { flex:1; background:#ffffff22; border-radius:14px; padding:.55rem .7rem; font-size:.75rem; }
.kw-mock-row b { display:block; font-size:1.1rem; }
.kw-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:1rem; margin:.5rem 0 1.2rem; }
.kw-card { background:white; border-radius:20px; padding:1.2rem 1.3rem; box-shadow:0 10px 28px #143c8c14; }
.kw-card .ic { font-size:1.8rem; }.kw-card h3 { margin:.3rem 0 .2rem; }.kw-card p { margin:0; color:#4a5878; }
.kw-mini { background:white; border-radius:20px; padding:1rem 1.2rem; box-shadow:0 10px 28px #143c8c14; }
.kw-mini .bars { display:flex; align-items:flex-end; gap:6px; height:60px; margin-bottom:.6rem; }
.kw-mini .bars span { flex:1; background:#cfe1ff; border-radius:6px 6px 0 0; }.kw-mini .bars span.on { background:#1a6cc0; }
.kw-mini h4 { margin:.2rem 0; }.kw-mini p { margin:0; color:#4a5878; font-size:.92rem; }
.kw-mini .tip { background:#eaf7ee; color:#1c6b3a; border-radius:10px; padding:.35rem .6rem; margin:.3rem 0; font-size:.85rem; }
.kw-banner { background:linear-gradient(120deg,#0B1B3A,#0f5cab); color:white; border-radius:26px; text-align:center; padding:2rem 1rem 1.2rem; margin:1.5rem 0 1rem; }
.kw-banner h2 { color:white; margin:0 0 .3rem; font-size:clamp(1.5rem,3.5vw,2.2rem); }.kw-banner p { margin:0; opacity:.85; }
.kw-ai-note,.kw-footer { color:#6b7a99; font-size:.85rem; }.kw-footer { text-align:center; padding:1.5rem 0 .5rem; }
[data-testid="stHeaderActionElements"] { display:none !important; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"], [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] { border-radius:999px !important; padding:.55rem 1.5rem !important; font-weight:700 !important; box-shadow:inset 0 2px 3px #ffffffa0, 0 8px 20px #1a6cc030 !important; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] { background:linear-gradient(180deg,#4da3ef,#1a6cc0 52%,#0a4688) !important; border:1px solid #ffffffa0 !important; color:white !important; }
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] { background:linear-gradient(180deg,#fff,#e4f0ff) !important; border:1px solid #b9d6ff !important; color:#0b4fb8 !important; }
/* button placement: short pills instead of stretched bars */
/* centered section titles (card text stays left) */
[data-testid="stMarkdownContainer"] h3 { text-align:center; }
.kw-card h3 { text-align:left; }
.st-key-advice_section { background:linear-gradient(180deg,#d4e6ff,#c2dcff); border-radius:28px; padding:1.4rem 1.5rem; margin:.8rem 0; }
.kw-advice-text { text-align:center; max-width:52rem; margin:0 auto .6rem; }
.kw-ways { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:2rem; text-align:center; padding:1rem 0 .6rem; }
.kw-ways img { width:92px; height:92px; }
.kw-ways h4 { margin:.6rem 0 .3rem; font-size:1.15rem; font-weight:800; }
.kw-ways p { margin:0 auto; max-width:17rem; color:#4a5878; font-size:.95rem; }
@media(max-width:700px) { .kw-mock { margin-top:1rem; }.kw-mock-row { flex-wrap:wrap; }.kw-mock-row div { min-width:28%; } }
</style>
"""

# Each section is a full-width "room" with its own background (landing page only).
ROOM_CSS = """
<style>
/* no top bar and no outer card, so nothing covers the logo */
.stApp [data-testid="stHeader"] { display:none !important; }
.stApp { background:#ffffff !important; }
html body .stApp [data-testid="stMainBlockContainer"] {
  margin:0 !important; padding:0 !important; width:100% !important; max-width:100% !important;
  background:transparent !important; border-radius:0 !important; box-shadow:none !important; }
html body .stApp [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { gap:0 !important; }

.stApp [class*="st-key-room_"] {
  box-sizing:border-box; width:100% !important;
  padding:4rem max(1.2rem, calc((100% - 1150px) / 2)) !important; }
.stApp .st-key-room_hero { background:#ffffff; padding-top:1.5rem !important; padding-bottom:2.5rem !important; }
.stApp .st-key-room_try { background:#e3eeff; }
.stApp .st-key-room_try .kw-ap-arch { background:#1D3D70; }
.stApp .st-key-room_helps { background:#ffffff; }
.stApp .st-key-room_poke { background:#f3f8ff; }
.stApp .st-key-room_cta { background:linear-gradient(120deg,#0B1B3A,#0f5cab); }
.stApp .st-key-room_footer { background:#ffffff; padding-top:.5rem !important; padding-bottom:1rem !important; }

/* the room is the background now, so inner boxes are removed */
.stApp .st-key-room_try .kw-section-title { background:none; margin:0; padding:0; }
.stApp .st-key-room_cta .kw-banner { background:none; box-shadow:none; margin:0; padding:0; border-radius:0; }
.stApp .st-key-room_cta .kw-banner::before, .stApp .st-key-room_cta .kw-banner::after { display:none; }

/* centre the Start saving button */
.stApp .st-key-final_cta, .stApp .st-key-final_cta [data-testid="stButton"], .stApp .st-key-final_cta .stButton {
  width:100% !important; display:flex !important; justify-content:center !important; }
html body .stApp .st-key-final_cta button {
  width:auto !important; min-width:220px; margin:1.2rem auto 0 !important; }
/* guest button: outlined pill under Start saving, same size */
.stApp .st-key-continue_guest, .stApp .st-key-continue_guest [data-testid="stButton"], .stApp .st-key-continue_guest .stButton {
  width:100% !important; display:flex !important; justify-content:center !important; }
html body .stApp .st-key-continue_guest button {
  width:auto !important; min-width:220px; margin:.2rem auto 0 !important; padding:.6rem 1.5rem !important;
  background:transparent !important; border:1.5px solid #ffffffa0 !important; border-radius:999px !important; box-shadow:none !important; }
html body .stApp .st-key-continue_guest button * { color:#ffffff !important; font-weight:700 !important; }
html body .stApp .st-key-continue_guest button:hover { background:#ffffff1f !important; }
</style>
"""

AUTH_CSS = """
<style>
/* ---------- dialog shell ---------- */
div[role="dialog"] {
  position:relative; overflow:hidden !important;
  border-radius:22px !important; background:#ffffff !important;
  border:0 !important; box-shadow:0 30px 80px #0a2d5c55 !important;
}
/* decorative circle peeking in from the bottom-right corner */
div[role="dialog"]::after {
  content:""; position:absolute; width:130px; height:130px; right:-62px; bottom:-62px;
  border-radius:50%; pointer-events:none; z-index:0;
  background:radial-gradient(circle at 35% 30%, #4da3ef, #0d5aa7 65%, #083f7a);
}
/* the dialog's own "KuryenteWise" heading is replaced by the welcome panel */
div[role="dialog"] > div:first-child { padding-bottom:0 !important; }
div[role="dialog"] > div:first-child [data-testid="stMarkdownContainer"] p { visibility:hidden; }

/* ---------- left welcome panel ---------- */
.kw-auth-welcome {
  position:relative; overflow:hidden; box-sizing:border-box;
  min-height:480px; padding:2.4rem 1.6rem; color:#fff;
  background:linear-gradient(160deg,#2a7fd4 0%,#0f5cab 45%,#0a4688 100%);
  border-radius:18px 48% 48% 18px / 18px 32% 32% 18px;
}
.kw-auth-welcome.signup { min-height:600px; }
.kw-auth-welcome.reset { min-height:620px; }
.kw-auth-brand { font-size:.72rem; font-weight:700; letter-spacing:.16em; opacity:.9; }
.kw-auth-welcome h2 {
  color:#fff !important; margin:3rem 0 .2rem !important; padding:0 !important;
  font-size:2.1rem !important; font-weight:800 !important; letter-spacing:.07em;
}
.kw-auth-headline { font-size:.78rem; font-weight:700; letter-spacing:.1em; margin-bottom:.8rem; }
.kw-auth-welcome p { color:#d9ecff; font-size:.84rem; line-height:1.55; max-width:13rem; }
.kw-auth-orb {
  position:absolute; display:block; border-radius:50%;
  background:radial-gradient(circle at 35% 30%, #4da3ef 0%, #1a6cc0 45%, #0b4a8f 100%);
  box-shadow:inset -10px -14px 30px #06336655, 0 18px 35px #021f4466;
}
.kw-auth-orb.one { width:230px; height:230px; left:-95px; bottom:-85px; }
.kw-auth-orb.two { width:145px; height:145px; right:12%; bottom:70px; }

/* ---------- right form side ---------- */
.kw-auth-title { font-size:1.85rem; font-weight:800; color:#1b2a3d; line-height:1.15; margin-top:1rem; }
.kw-auth-sub { color:#7a879a; font-size:.82rem; margin:.25rem 0 .6rem; }
div[role="dialog"] [data-testid="stForm"] { background:transparent !important; border:0 !important; box-shadow:none !important; padding:0 !important; }
div[role="dialog"] [data-testid="stWidgetLabel"] p { font-size:.78rem; color:#5d6b80; font-weight:600; }

/* soft grey inputs with icons */
div[role="dialog"] [data-testid="stTextInputRootElement"] {
  background:#eef2f7 !important; border:1px solid transparent !important; border-radius:8px !important;
}
div[role="dialog"] [data-testid="stTextInputRootElement"]:focus-within { border-color:#1f6fc5 !important; }
div[role="dialog"] [data-testid="stTextInputRootElement"] > div { background:#eef2f7 !important; }
div[role="dialog"] input {
  background-color:#eef2f7 !important; font-size:.9rem;
  padding-left:2.5rem !important; background-repeat:no-repeat !important;
  background-position:.85rem center !important; background-size:16px !important;
}
div[role="dialog"] input[aria-label="Full name"] {
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%231b2a3d'%3E%3Ccircle cx='12' cy='8' r='4.5'/%3E%3Cpath d='M3 21c0-4.4 4-7.5 9-7.5s9 3.1 9 7.5z'/%3E%3C/svg%3E") !important;
}
div[role="dialog"] input[aria-label="Email"],
div[role="dialog"] input[aria-label="Account email"] {
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%231b2a3d'%3E%3Cpath d='M2 5h20v14H2zm2 2v.6l8 5 8-5V7z'/%3E%3C/svg%3E") !important;
}
div[role="dialog"] input[aria-label="Password"],
div[role="dialog"] input[aria-label="New password"],
div[role="dialog"] input[aria-label="Confirm password"] {
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%231b2a3d'%3E%3Cpath d='M7 10V7a5 5 0 0 1 10 0v3h1.5v11h-13V10zm2 0h6V7a3 3 0 0 0-6 0z'/%3E%3C/svg%3E") !important;
}

div[role="dialog"] input[aria-label="Reset link or code"] {
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%231b2a3d'%3E%3Cpath d='M10.6 13.4a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1 1.4 1.4 1-1a2 2 0 0 1 2.9 2.9l-3 3a2 2 0 0 1-2.9 0zM13.4 10.6a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1-1.4-1.4-1 1a2 2 0 0 1-2.9-2.9l3-3a2 2 0 0 1 2.9 0z'/%3E%3C/svg%3E") !important;
}

/* Forgot password link and the Reset password pop-up buttons */
div[role="dialog"] .st-key-forgot_link { margin:.2rem 0 .3rem; }
div[role="dialog"] .st-key-reset_send button, div[role="dialog"] .st-key-reset_apply button {
  width:100% !important; border-radius:8px !important; padding:.6rem 1rem !important; box-shadow:none !important;
}
div[role="dialog"] .st-key-reset_send button { background:#e3eeff !important; border:1px solid #b9d6ff !important; }
div[role="dialog"] .st-key-reset_send button, div[role="dialog"] .st-key-reset_send button * { color:#0b4a8b !important; }
div[role="dialog"] .st-key-reset_apply button { background:#0b4a8b !important; border:0 !important; box-shadow:0 8px 18px #0b4a8b40 !important; }
div[role="dialog"] .st-key-reset_apply button, div[role="dialog"] .st-key-reset_apply button * { color:#fff !important; }
div[role="dialog"] .st-key-reset_apply button:hover { background:#093d73 !important; }

/* solid navy submit button (overrides the landing page's pill buttons) */
div[role="dialog"] [data-testid="stFormSubmitButton"] button,
div[role="dialog"] [data-testid="stBaseButton-primaryFormSubmit"] {
  width:100% !important; margin-top:.3rem;
  background:#0b4a8b !important; color:#fff !important;
  border:0 !important; border-radius:8px !important;
  box-shadow:0 8px 18px #0b4a8b40 !important; padding:.6rem 1rem !important;
}
div[role="dialog"] [data-testid="stBaseButton-primaryFormSubmit"]:hover { background:#093d73 !important; }

/* "or" divider and switch line under the form */
.kw-auth-or { display:flex; align-items:center; gap:.6rem; color:#a0abbb; font-size:.75rem; margin:.4rem 0 .1rem; }
.kw-auth-or::before, .kw-auth-or::after { content:""; flex:1; height:1px; background:#dde3ec; }
.kw-auth-switch { color:#7a879a; font-size:.8rem; text-align:right; }
div[role="dialog"] .st-key-auth_switch p { color:#0b4a8b !important; font-weight:700; font-size:.8rem; }
div[role="dialog"] [data-testid="stBaseButton-tertiary"]:hover { text-decoration:underline; }
div[role="dialog"] [data-testid="stBaseButton-tertiary"] {
  color:#0b4a8b !important; font-weight:700 !important; font-size:.8rem !important;
  padding:0 !important; min-height:0 !important; box-shadow:none !important; background:none !important; border:0 !important;
}

/* ---------- mobile ---------- */
@media (max-width:640px) {
  .kw-auth-welcome, .kw-auth-welcome.signup, .kw-auth-welcome.reset { min-height:170px; padding:1.2rem; border-radius:18px; }
  .kw-auth-welcome h2 { margin:.8rem 0 .2rem !important; font-size:1.5rem !important; }
  .kw-auth-welcome p { display:none; }
  .kw-auth-orb.one { width:120px; height:120px; left:auto; right:-30px; bottom:-50px; }
  .kw-auth-orb.two { width:60px; height:60px; right:90px; bottom:-15px; }
  div[role="dialog"]::after { display:none; }
  .kw-auth-switch { text-align:left; }
}
</style>
"""

AUTH_COPY = {
    "Log in": ("Welcome back", "Log in to open your saved household."),
    "Sign up": ("Create your free account", "Save appliances, bills, forecasts, and reports."),
    "Reset password": ("Reset your password", "Get a reset email, then choose a new password."),
}

# left blue panel text: heading, tagline, small paragraph
_WELCOME = ("WELCOME", "YOUR HOME, YOUR KURYENTE", "Understand your electricity use and keep your household bills in view.")
PANEL_COPY = {
    "Log in": _WELCOME,
    "Sign up": _WELCOME,
    "Reset password": ("RESET", "GET BACK TO YOUR KURYENTE", "Enter your email, then paste the link from the email to choose a new password."),
}
# line next to the bottom link: question, link label
SWITCH_COPY = {
    "Log in": ("Don’t have an account?", "Sign up"),
    "Sign up": ("Already have an account?", "Log in"),
    "Reset password": ("Remembered your password?", "Log in"),
}


def _icon(body):
    """Original line icon on a soft blue dot, returned as an <img> tag."""
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 96 96'>"
           "<circle cx='30' cy='30' r='24' fill='#9cc8ff' opacity='.65'/>"
           "<g fill='none' stroke='#12305c' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'>"
           f"{body}</g></svg>")
    return f"<img alt='' src='data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}'>"


# magnifier over a fingerprint
FIND_ICON = _icon(
    "<circle cx='42' cy='42' r='28'/><path d='M63 63l8 8'/><path d='M70 74l4-4 13 13-4 4z' fill='#fff'/>"
    "<g stroke-width='3'><path d='M29 52c-3-13 2-24 13-24s16 9 13 24'/><path d='M36 57c-2-9-3-21 6-21s8 10 6 21'/>"
    "<path d='M42 45v13'/></g>")
# bill with a lightning bolt and a down arrow
BILL_ICON = _icon(
    "<path d='M26 14h36l12 12v30M54 82H26V14'/><path d='M62 14v12h12'/>"
    "<path d='M46 24l-9 15h8l-3 12 13-17h-8l5-10z' fill='#4da3ef'/><path d='M36 60h24M36 70h14'/>"
    "<path d='M70 62v22M62 77l8 8 8-8'/>")
# scissors cutting a money bill
CUT_ICON = _icon(
    "<rect x='12' y='18' width='72' height='34' rx='5' fill='#dcecff'/><circle cx='48' cy='35' r='9'/>"
    "<path d='M36 30l22 38M60 30L38 68' stroke-width='5'/>"
    "<circle cx='32' cy='75' r='9' fill='#fff'/><circle cx='64' cy='75' r='9' fill='#fff'/>")


def _switch_auth(mode):
    st.session_state["auth_choice"] = mode


def _open_reset():
    """Called by the Forgot password? link: show the Reset password pop-up."""
    st.session_state["auth_choice"] = "Reset password"


@st.dialog("KuryenteWise", width="medium")
def auth_dialog():
    choice = st.session_state.get("auth_choice", "Sign up")
    register = choice == "Sign up"
    panel_class = {"Sign up": "signup", "Reset password": "reset"}.get(choice, "")
    heading, tagline, blurb = PANEL_COPY[choice]
    left, right = st.columns([.9, 1.1], gap="medium", vertical_alignment="top")
    with left:
        st.markdown(
            f"<div class='kw-auth-welcome {panel_class}'>"
            "<div class='kw-auth-brand'>⚡ KURYENTEWISE</div>"
            f"<h2>{heading}</h2>"
            f"<div class='kw-auth-headline'>{tagline}</div>"
            f"<p>{blurb}</p>"
            "<i class='kw-auth-orb one'></i><i class='kw-auth-orb two'></i>"
            "</div>",
            unsafe_allow_html=True,
        )
    with right:
        title, subtitle = AUTH_COPY[choice]
        st.markdown(f"<div class='kw-auth-title'>{title}</div><div class='kw-auth-sub'>{subtitle}</div>", unsafe_allow_html=True)
        if choice == "Reset password":
            reset_fields()
        else:
            _account_form(register, on_forgot=_open_reset)
        st.markdown("<div class='kw-auth-or'>or</div>", unsafe_allow_html=True)
        prompt, link = st.columns([1.35, 1], gap="small", vertical_alignment="center")
        question, other = SWITCH_COPY[choice]
        prompt.markdown(f"<div class='kw-auth-switch'>{question}</div>", unsafe_allow_html=True)
        link.button(other, key="auth_switch", type="tertiary", on_click=_switch_auth, args=(other,))


def _open_auth(label, key, mode, primary=True, full=False):
    icon = ":material/login:" if mode == "login" else ":material/bolt:"
    if st.button(label, key=key, type="primary" if primary else "secondary", icon=icon, width="stretch" if full else "content"):
        st.session_state["auth_choice"] = "Log in" if mode == "login" else "Sign up"
        auth_dialog()


def render():
    st.markdown(CSS + ROOM_CSS + AUTH_CSS, unsafe_allow_html=True)

    with st.container(key="room_hero"):
        # the buttons are pinned onto the hero card by the CSS in utils/hero.py
        with st.container(key="hero_wrap"):
            hero_stage("PHP 4,488", "340", "13.20", "Next month, if nothing changes",
                       logo_svg=LOGO.read_text(encoding="utf-8"))
            _open_auth("Get started", "top_cta", "signup")
            _open_auth("Generate the bill", "hero_cta", "signup")

    with st.container(key="room_try"):
        render_estimator(_open_auth)

    with st.container(key="room_helps"):
        st.markdown("### Three ways it helps")
        ways = [
            (FIND_ICON, "Find the culprit", "Add your appliances and see which one is quietly eating your pesos."),
            (BILL_ICON, "Read your bills", "Enter past bills and see where next month is heading."),
            (CUT_ICON, "Cut smart", "Get habit changes ranked by how many pesos each one saves."),
        ]
        items = "".join(f"<div>{icon}<h4>{title}</h4><p>{text}</p></div>" for icon, title, text in ways)
        st.markdown(f"<div class='kw-ways'>{items}</div>", unsafe_allow_html=True)

    with st.container(key="room_poke"):
        st.markdown("### Poke around")
        st.markdown(
            """
        <div class="kw-grid">
          <div class="kw-mini"><div class="bars"><span style="height:70%"></span><span style="height:62%"></span><span style="height:55%"></span><span class="on" style="height:46%"></span></div><h4>Bill history</h4><p>See your bills in order and check where the forecast data comes from.</p></div>
          <div class="kw-mini"><div class="bars"><span style="height:70%"></span><span style="height:62%"></span><span style="height:55%"></span><span class="on" style="height:38%"></span></div><h4>What-if simulator</h4><p>Run the aircon one hour less and watch the estimate change.</p></div>
          <div class="kw-mini"><div class="tip">Shorten use · see estimated PHP savings</div><div class="tip">Check alerts against your bills</div><h4>Household insights</h4><p>Spot cost shares, unusual usage, and the easiest ways to save.</p></div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    with st.container(key="room_cta"):
        st.markdown("""
    <div class="kw-banner"><h2>Know your bill before it knows you.</h2><p>Save your household once, and come back whenever the kuryente feels high.</p></div>
    """, unsafe_allow_html=True)
        _open_auth("Start saving", "final_cta", "signup")
        if st.button("Continue as guest", key="continue_guest"):
            st.session_state["guest_mode"] = True
            st.session_state["appliances"] = []
            st.session_state["history"] = []
            st.session_state["rate"] = 13.0
            st.rerun()

    with st.container(key="room_footer"):
        st.markdown('<div class="kw-footer">KuryenteWise · BSIT-3B · Applications Development and Emerging Technologies</div>', unsafe_allow_html=True)