"""Public landing page with an engaging estimator and account pop-up."""
from pathlib import Path

import streamlit as st

from utils.appliances import COMMON_APPLIANCES, DEFAULT_RATE_PER_KWH
from utils.auth import _account_form
from utils.estimator import appliance_kwh, duty_cycle

LOGO = Path(__file__).resolve().parent / "assets" / "logo.svg"

CSS = """
<style>
.kw-hero-tag { display:inline-block; background:#E3EEFF; color:#1768dd; font-weight:700; letter-spacing:.04em; font-size:.8rem; padding:.35rem .8rem; border-radius:999px; }
.kw-hero-title { font-size:clamp(2.2rem,5.5vw,4rem); line-height:1.05; margin:.4em 0 .3em; font-weight:800; }
.kw-hero-title span { background:linear-gradient(90deg,#2F80FF,#7B61FF); -webkit-background-clip:text; background-clip:text; color:transparent; }
.kw-hero-sub { font-size:1.12rem; max-width:36rem; color:#33415c; margin-bottom:1rem; }
.kw-mock { background:linear-gradient(135deg,#1768dd,#2F80FF 55%,#6aa8ff); color:white; border-radius:24px; padding:1.3rem 1.5rem; box-shadow:0 22px 50px #1768dd40; }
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
.kw-mini .bars span { flex:1; background:#cfe1ff; border-radius:6px 6px 0 0; }.kw-mini .bars span.on { background:#2F80FF; }
.kw-mini h4 { margin:.2rem 0; }.kw-mini p { margin:0; color:#4a5878; font-size:.92rem; }
.kw-mini .tip { background:#eaf7ee; color:#1c6b3a; border-radius:10px; padding:.35rem .6rem; margin:.3rem 0; font-size:.85rem; }
.kw-banner { background:linear-gradient(120deg,#0B1B3A,#1768dd); color:white; border-radius:26px; text-align:center; padding:2rem 1rem 1.2rem; margin:1.5rem 0 1rem; }
.kw-banner h2 { color:white; margin:0 0 .3rem; font-size:clamp(1.5rem,3.5vw,2.2rem); }.kw-banner p { margin:0; opacity:.85; }
.kw-ai-note,.kw-footer { color:#6b7a99; font-size:.85rem; }.kw-footer { text-align:center; padding:1.5rem 0 .5rem; }
[data-testid="stHeaderActionElements"] { display:none !important; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"], [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] { border-radius:999px !important; padding:.55rem 1.5rem !important; font-weight:700 !important; box-shadow:inset 0 2px 3px #ffffffa0, 0 8px 20px #2f80ff30 !important; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] { background:linear-gradient(180deg,#7fcbff,#2F80FF 52%,#0a5bd8) !important; border:1px solid #ffffffa0 !important; color:white !important; }
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] { background:linear-gradient(180deg,#fff,#e4f0ff) !important; border:1px solid #b9d6ff !important; color:#0b4fb8 !important; }
@media(max-width:700px) { .kw-mock { margin-top:1rem; }.kw-mock-row { flex-wrap:wrap; }.kw-mock-row div { min-width:28%; } }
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
div[role="dialog"] input[aria-label="Email"] {
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%231b2a3d'%3E%3Cpath d='M2 5h20v14H2zm2 2v.6l8 5 8-5V7z'/%3E%3C/svg%3E") !important;
}
div[role="dialog"] input[aria-label="Password"],
div[role="dialog"] input[aria-label="Confirm password"] {
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%231b2a3d'%3E%3Cpath d='M7 10V7a5 5 0 0 1 10 0v3h1.5v11h-13V10zm2 0h6V7a3 3 0 0 0-6 0z'/%3E%3C/svg%3E") !important;
}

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
  .kw-auth-welcome, .kw-auth-welcome.signup { min-height:170px; padding:1.2rem; border-radius:18px; }
  .kw-auth-welcome h2 { margin:.8rem 0 .2rem !important; font-size:1.5rem !important; }
  .kw-auth-welcome p { display:none; }
  .kw-auth-orb.one { width:120px; height:120px; left:auto; right:-30px; bottom:-50px; }
  .kw-auth-orb.two { width:60px; height:60px; right:90px; bottom:-15px; }
  div[role="dialog"]::after { display:none; }
  .kw-auth-switch { text-align:left; }
}
</style>
"""

PRIVACY = """**What we store:** your name, email, appliance list, electricity rate and bills.

**Why:** only to show your estimates, forecasts and reports.

**Where:** in Supabase, protected so each account can read only its own household. Your password is handled by Supabase and is never stored by this app. To keep you signed in after a refresh, this browser stores a sign-in token until you log out, so log out on shared computers.

**Your choice:** open **Account** and choose **Delete my account** to remove your account and saved data. This is a student project for BSIT-3B."""

AUTH_COPY = {
    "Log in": ("Welcome back", "Log in to open your saved household."),
    "Sign up": ("Create your free account", "Save appliances, bills, forecasts, and reports."),
}


def _switch_auth(mode):
    st.session_state["auth_choice"] = mode


@st.dialog("KuryenteWise", width="medium")
def auth_dialog():
    choice = st.session_state.get("auth_choice", "Sign up")
    register = choice == "Sign up"
    left, right = st.columns([.9, 1.1], gap="medium", vertical_alignment="top")
    with left:
        st.markdown(
            f"<div class='kw-auth-welcome {'signup' if register else ''}'>"
            "<div class='kw-auth-brand'>⚡ KURYENTEWISE</div>"
            "<h2>WELCOME</h2>"
            "<div class='kw-auth-headline'>YOUR HOME, YOUR KURYENTE</div>"
            "<p>Understand your electricity use and keep your household bills in view.</p>"
            "<i class='kw-auth-orb one'></i><i class='kw-auth-orb two'></i>"
            "</div>",
            unsafe_allow_html=True,
        )
    with right:
        title, subtitle = AUTH_COPY[choice]
        st.markdown(f"<div class='kw-auth-title'>{title}</div><div class='kw-auth-sub'>{subtitle}</div>", unsafe_allow_html=True)
        _account_form(register)
        st.markdown("<div class='kw-auth-or'>or</div>", unsafe_allow_html=True)
        prompt, link = st.columns([1.35, 1], gap="small", vertical_alignment="center")
        other = "Log in" if register else "Sign up"
        prompt.markdown(
            f"<div class='kw-auth-switch'>{'Already have an account?' if register else 'Don’t have an account?'}</div>",
            unsafe_allow_html=True,
        )
        link.button(other, key="auth_switch", type="tertiary", on_click=_switch_auth, args=(other,))


def _open_auth(label, key, mode, primary=True, full=False):
    icon = ":material/login:" if mode == "login" else ":material/bolt:"
    if st.button(label, key=key, type="primary" if primary else "secondary", icon=icon, width="stretch" if full else "content"):
        st.session_state["auth_choice"] = "Log in" if mode == "login" else "Sign up"
        auth_dialog()


def render():
    st.markdown(CSS + AUTH_CSS, unsafe_allow_html=True)

    logo_col, cta_col = st.columns([5, 1.6], vertical_alignment="center")
    with logo_col:
        st.image(LOGO.read_text(encoding="utf-8"), width=185)
    with cta_col:
        _open_auth("Get started", "top_cta", "signup", full=True)

    left, right = st.columns([1.1, 1], vertical_alignment="center")
    with left:
        st.markdown(
            """
            <span class="kw-hero-tag">⚡ MADE FOR FILIPINO HOMES</span>
            <h1 class="kw-hero-title">Know your bill <span>before it arrives.</span></h1>
            <p class="kw-hero-sub">See which appliance is using the most power, estimate next month's bill, and find practical ways to save. Try the estimator below, no account needed.</p>
            """,
            unsafe_allow_html=True,
        )
        _open_auth("Create a free account", "hero_cta", "signup")
        st.caption("Try the estimator first. Sign in only when you want to save your household.")
        st.markdown('<div class="kw-ai-note">🤖 Local machine-learning forecasts · No external AI service</div>', unsafe_allow_html=True)
    with right:
        st.markdown(
            """
            <div class="kw-mock">
              <div class="kw-mock-top"><span>⚡ SAMPLE FORECAST</span><i>example only</i></div>
              <div class="kw-mock-big">PHP 4,488</div>
              <div class="kw-mock-sub">example bill · 340 kWh</div>
              <svg viewBox="0 0 300 90" preserveAspectRatio="none">
                <polyline points="0,18 50,26 100,34 150,40 200,46" fill="none" stroke="white" stroke-width="4" stroke-linecap="round"/>
                <polyline points="200,46 250,52 292,56" fill="none" stroke="white" stroke-width="4" stroke-dasharray="3 9"/>
              </svg>
              <div class="kw-mock-row"><div><b>340</b>kWh</div><div><b>3</b>months shown</div><div><b>3</b>sample tips</div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### Try it now — no account needed")
    columns = st.columns([2, 1, 1, 1])
    appliance = columns[0].selectbox("Choose an appliance", list(COMMON_APPLIANCES), key="public_appliance")
    quantity = columns[1].number_input("How many?", min_value=1, max_value=20, value=1, key="public_quantity")
    is_fridge = duty_cycle(appliance) < 1
    hours = columns[2].number_input("Hours plugged in daily" if is_fridge else "Hours used daily", min_value=0.0, max_value=24.0,
                                    value=24.0 if is_fridge else 4.0, step=0.5, key="public_hours_fridge" if is_fridge else "public_hours")
    rate = columns[3].number_input("Your PHP/kWh rate", min_value=1.0, max_value=100.0, value=float(DEFAULT_RATE_PER_KWH), step=0.1, key="public_rate")
    monthly_kwh = appliance_kwh(COMMON_APPLIANCES[appliance], quantity, hours, name=appliance)
    monthly_cost = monthly_kwh * rate
    saved_pesos = appliance_kwh(COMMON_APPLIANCES[appliance], quantity, min(1.0, hours)) * rate
    result, tip = st.columns(2)
    result.metric("Estimated monthly cost", f"PHP {monthly_cost:,.2f}", f"{monthly_kwh:,.1f} kWh")
    if is_fridge:
        tip.success("Keep it plugged in. Save by opening the door less, checking the door seal and not putting in hot food.")
    else:
        tip.success(f"Use it one hour less per day and save about PHP {saved_pesos:,.2f} per month.")
    st.caption("Quick estimate from wattage and hours. Actual bills vary with appliance cycling and provider charges.")

    nudge, nudge_button = st.columns([3, 1.2], vertical_alignment="center")
    nudge.markdown(f"**That's PHP {monthly_cost * 12:,.0f} a year from one appliance.** Add your household to see the full picture.")
    with nudge_button:
        _open_auth("Save my household", "estimate_cta", "signup", primary=False, full=True)

    st.markdown("### How KuryenteWise helps")
    st.markdown(
        """
        <div class="kw-grid">
          <div class="kw-card"><div class="ic">🧮</div><h3>Estimate</h3><p>Add appliances and see a monthly usage and cost estimate.</p></div>
          <div class="kw-card"><div class="ic">🔮</div><h3>Understand</h3><p>Enter past bills to see a forecast and usage changes.</p></div>
          <div class="kw-card"><div class="ic">💡</div><h3>Save</h3><p>Compare actions ranked by estimated peso savings.</p></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### What you can explore")
    st.markdown(
        """
        <div class="kw-grid">
          <div class="kw-mini"><div class="bars"><span style="height:70%"></span><span style="height:62%"></span><span style="height:55%"></span><span class="on" style="height:46%"></span></div><h4>Bill history</h4><p>See bills in order and review the forecast data source.</p></div>
          <div class="kw-mini"><div class="bars"><span style="height:70%"></span><span style="height:62%"></span><span style="height:55%"></span><span class="on" style="height:38%"></span></div><h4>What-if simulator</h4><p>Change appliance hours and compare a new estimate.</p></div>
          <div class="kw-mini"><div class="tip">Shorten use · see estimated PHP savings</div><div class="tip">Check alerts against your bills</div><h4>Household insights</h4><p>Understand cost shares, unusual usage, and saving options.</p></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### What do I get with an account?")
    st.dataframe(
        [
            {"Feature": "Try the estimator", "Without account": "Yes", "With account": "Yes"},
            {"Feature": "Save appliances and bills", "Without account": "No", "With account": "Yes"},
            {"Feature": "Household forecast and history", "Without account": "No", "With account": "Yes"},
            {"Feature": "Download a household report", "Without account": "No", "With account": "Yes"},
        ],
        hide_index=True,
        width="stretch",
    )

    st.markdown("### How does the AI work?")
    st.write("Local machine-learning models compare bill patterns and classify supported questions. Saving tips and anomaly checks use clear calculations on the household data you enter. Nothing is sent to a generative AI service.")
    with st.expander("Quick questions"):
        st.markdown("""**Do I need to log in?** No. The estimator works without an account. Sign in only to save appliances and bills.

**Nganong mag-log in man ko nga wala pa ko kabalo unsa ni nga app?** You can explore this page and try an estimate first. The account forms open only when you choose a button.

**Does KuryenteWise read my meter?** No. You enter appliance details and bill readings yourself.

**Are forecasts guaranteed?** No. They are estimates based on available bill history, and the app shows the training source.""")

    with st.expander("Privacy notice"):
        st.markdown(PRIVACY)

    st.markdown("""
    <div class="kw-banner"><h2>Ready to understand your bill?</h2><p>Create an account when you want to save your household and return later.</p></div>
    """, unsafe_allow_html=True)
    _, middle, _ = st.columns([1, 1, 1])
    with middle:
        _open_auth("Create account", "final_cta", "signup", full=True)
    st.markdown('<div class="kw-footer">KuryenteWise · BSIT-3B · Applications Development and Emerging Technologies</div>', unsafe_allow_html=True)