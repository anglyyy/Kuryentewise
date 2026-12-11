"""Public landing page and no-account electricity estimator."""
import streamlit as st

from utils.appliances import COMMON_APPLIANCES, DEFAULT_RATE_PER_KWH
from utils.auth import _account_form
from utils.estimator import appliance_kwh


def render():
    st.markdown(
        """
        <div class="kw-public-hero">
          <span class="kw-public-tag">⚡ KURYENTEWISE · MADE FOR FILIPINO HOMES</span>
          <h1>What will your next<br>electric bill look like?</h1>
          <p>Try a quick estimate. Find out which appliance may be driving your bill.
          No account or bill upload needed to get started.</p>
        </div>
        <style>
        .kw-public-hero { padding: 1.2rem .2rem 1.7rem; }
        .kw-public-tag { color:#1768dd; font-weight:700; letter-spacing:.04em; }
        .kw-public-hero h1 { font-size:clamp(2.4rem,7vw,5rem); line-height:1.04; margin:.35em 0; }
        .kw-public-hero p { max-width:46rem; font-size:1.14rem; }
        .kw-public-card { background:white; border-radius:20px; padding:1.2rem 1.4rem; margin:.5rem 0 1rem; box-shadow:0 10px 28px #143c8c12; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Try the estimator — no sign-in needed")
    columns = st.columns([2, 1, 1, 1])
    appliance = columns[0].selectbox("Choose an appliance", list(COMMON_APPLIANCES), key="public_appliance")
    quantity = columns[1].number_input("How many?", min_value=1, max_value=20, value=1, key="public_quantity")
    hours = columns[2].number_input("Hours used daily", min_value=0.0, max_value=24.0, value=4.0, step=0.5, key="public_hours")
    rate = columns[3].number_input("Your PHP/kWh rate", min_value=1.0, max_value=100.0, value=float(DEFAULT_RATE_PER_KWH), step=0.1, key="public_rate")

    monthly_kwh = appliance_kwh(COMMON_APPLIANCES[appliance], quantity, hours)
    monthly_cost = monthly_kwh * rate
    saved_kwh = appliance_kwh(COMMON_APPLIANCES[appliance], quantity, min(1.0, hours))
    saved_pesos = saved_kwh * rate
    result, tip = st.columns(2)
    result.metric("Estimated monthly cost", f"PHP {monthly_cost:,.2f}", f"{monthly_kwh:,.1f} kWh")
    tip.success(f"Try using it one hour less per day. That could save about PHP {saved_pesos:,.2f} per month.")
    st.caption("This is a quick estimate based on wattage and hours. Actual bills vary with appliance cycling and your provider's charges.")

    st.markdown("### How KuryenteWise helps")
    steps = st.columns(3)
    cards = [
        ("1 · Estimate", "Add appliances to see a simple monthly usage and cost estimate."),
        ("2 · Understand", "Enter past bills to see trends, unusual changes, and a next-bill forecast."),
        ("3 · Save", "Compare practical actions ranked by estimated kWh and peso savings."),
    ]
    for column, (title, description) in zip(steps, cards):
        with column:
            st.markdown(f"<div class='kw-public-card'><h3>{title}</h3><p>{description}</p></div>", unsafe_allow_html=True)

    st.markdown("### Why create an account?")
    st.dataframe(
        [
            {"What you can do": "Try the estimator", "Without an account": "Yes", "With an account": "Yes"},
            {"What you can do": "Save appliances and bill history", "Without an account": "No", "With an account": "Yes"},
            {"What you can do": "View your forecast and household insights", "Without an account": "No", "With an account": "Yes"},
            {"What you can do": "Download your household report", "Without an account": "No", "With an account": "Yes"},
        ],
        hide_index=True,
        width="stretch",
    )

    st.markdown("### What does ‘AI’ mean here?")
    st.write(
        "KuryenteWise uses small machine-learning models and clear calculation rules to study the bills and appliances you enter. "
        "It does not use a generative chatbot or send your questions to an AI service."
    )

    with st.expander("Quick questions"):
        st.markdown("""**Nganong mag-log in ko?** You do not have to log in to try the estimator. An account saves your appliances and bills for forecasts and reports.

**Does the app read my meter?** No. You enter appliance details and bill readings yourself.

**Are forecasts guaranteed?** No. They are estimates based on available bill history and show the training source.

**Can I use the estimator without an account?** Yes. The estimator above works without signing in.""")

    st.markdown("---")
    st.markdown("### Ready to save your household and bills?")
    st.write("Sign in or create an account below. You can keep exploring this page first.")
    login_tab, signup_tab = st.tabs(["Log in", "Sign up"])
    with login_tab:
        _account_form(False)
    with signup_tab:
        _account_form(True)

