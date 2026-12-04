
"""Gemini-powered energy-saving tips and chat assistant.
Includes rule-based fallbacks so KuryenteWise never breaks.
"""

import streamlit as st


# --------------------------------------------------
# GEMINI CONFIGURATION
# --------------------------------------------------

DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"


def _secret(key, default=""):
    """Safely retrieve values from Streamlit secrets."""
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


def _get_gemini_client():
    """Create and return a Gemini API client."""
    key = _secret("GEMINI_API_KEY")

    if not key or key.startswith("YOUR_"):
        raise ValueError(
            "Gemini API key is missing. Check .streamlit/secrets.toml."
        )

    from google import genai

    return genai.Client(api_key=key)


def _get_gemini_model():
    """Retrieve the configured Gemini model."""
    return _secret("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)


def _generate_response(prompt):
    """Send a prompt to Gemini and return its response."""
    client = _get_gemini_client()

    response = client.models.generate_content(
        model=_get_gemini_model(),
        contents=prompt
    )

    if not response or not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text


def _show_gemini_error(error):
    """Display the actual error instead of hiding it."""
    st.error(
        f"Gemini API Error: {type(error).__name__}: {error}"
    )


# --------------------------------------------------
# RULE-BASED ENERGY-SAVING TIPS
# --------------------------------------------------

def _fallback_tips(table, rate):

    top = table.sort_values(
        "kWh/month",
        ascending=False
    ).head(3)

    tips = []

    for _, r in top.iterrows():

        save = r["kWh/month"] * 0.2 * rate

        tips.append(
            f"- **{r['Appliance']}** uses "
            f"{r['kWh/month']} kWh/month. "
            f"Cutting its use by 20% could save about "
            f"PHP {save:,.0f} per month."
        )

    tips.append(
        "- Unplug chargers and idle devices; "
        "set aircon to 24-25 C; clean fan and aircon filters."
    )

    return "\n".join(tips)


# --------------------------------------------------
# AI ENERGY-SAVING ADVISOR
# --------------------------------------------------

def get_tips(table, rate, predicted_kwh, language="English"):

    key = _secret("GEMINI_API_KEY")

    if not key or key.startswith("YOUR_"):

        return (
            _fallback_tips(table, rate),
            "Rule-based tips (no Gemini key set)"
        )

    try:

        prompt = (
            "You are an energy-saving advisor for a Filipino household.\n"
            f"Reply in {language}.\n"
            f"Electricity rate: PHP {rate}/kWh.\n"
            f"Predicted next-month use: {predicted_kwh:.0f} kWh.\n"
            f"Appliance usage table:\n"
            f"{table.to_string(index=False)}\n\n"
            "Give 5 short, practical tips ranked by biggest savings. "
            "For each, estimate monthly savings in pesos. "
            "Use markdown bullets. No intro, no disclaimer."
        )

        answer = _generate_response(prompt)

        return answer, "Gemini AI"

    except Exception as e:

        _show_gemini_error(e)

        return (
            _fallback_tips(table, rate),
            "Rule-based tips (Gemini is unavailable)"
        )


# --------------------------------------------------
# RULE-BASED CHAT FALLBACK
# --------------------------------------------------

def _fallback_chat(question, table, rate, predicted_kwh):

    q = question.lower()

    # 1. Question mentions a specific appliance

    for _, r in table.iterrows():

        words = [
            w for w in "".join(
                c if c.isalnum() else " "
                for c in r["Appliance"].lower()
            ).split()
            if len(w) > 3
        ]

        if any(w in q for w in words) or (
            "aircon" in r["Appliance"].lower()
            and " ac" in f" {q}"
        ):

            per_hour = (
                r["kWh/month"] / r["Hours/day"] * rate
                if r["Hours/day"]
                else 0
            )

            return (
                f"**{r['Appliance']}** uses about "
                f"**{r['kWh/month']} kWh/month** "
                f"(PHP {r['Cost (PHP)']:,.0f}). "
                f"Each hour less per day saves roughly "
                f"**PHP {per_hour:,.0f}/month**. "
                "Open What-If in the bottom menu to test it."
            )

    # 2. Next-month bill or prediction

    if any(k in q for k in [
        "next month",
        "predict",
        "forecast",
        "magkano",
        "pila",
        "bill"
    ]):

        return (
            f"Your predicted next-month usage is about "
            f"**{predicted_kwh:,.0f} kWh**, which is roughly "
            f"**PHP {predicted_kwh * rate:,.0f}** "
            f"at PHP {rate}/kWh."
        )

    # 3. Energy-saving tips

    if any(k in q for k in [
        "save",
        "tip",
        "reduce",
        "lower",
        "cut",
        "tipid",
        "mura",
        "bawas"
    ]):

        return _fallback_tips(table, rate)

    # 4. Default response

    return (
        "I can answer questions like:\n"
        "- *How can I lower my aircon cost?*\n"
        "- *What is my bill next month?*\n"
        "- *Which appliance uses the most power?*\n\n"
        "(Add a Gemini key for open-ended answers.)"
    )


# --------------------------------------------------
# AI CHAT ASSISTANT
# --------------------------------------------------

def chat_reply(
    question,
    table,
    rate,
    predicted_kwh,
    history,
    language="English"
):

    key = _secret("GEMINI_API_KEY")

    if not key or key.startswith("YOUR_"):

        return (
            _fallback_chat(
                question,
                table,
                rate,
                predicted_kwh
            ),
            "Rule-based answer (no Gemini key set)"
        )

    try:

        convo = "\n".join(
            f"{m['role'].capitalize()}: {m['content']}"
            for m in history[-6:]
        )

        prompt = (
            "You are KuryenteWise, a friendly electricity-saving "
            "assistant for Filipino households.\n"
            f"Reply in {language}, briefly (max 120 words), "
            "using pesos. Only discuss electricity, appliances, "
            "bills and saving energy.\n"
            f"Rate: PHP {rate}/kWh.\n"
            f"Predicted next-month use: {predicted_kwh:.0f} kWh.\n"
            f"Household appliances:\n"
            f"{table.to_string(index=False)}\n\n"
            f"Conversation so far:\n{convo}\n"
            f"User: {question}\n"
            "Assistant:"
        )

        answer = _generate_response(prompt)

        return answer, "Gemini AI"

    except Exception as e:

        _show_gemini_error(e)

        return (
            _fallback_chat(
                question,
                table,
                rate,
                predicted_kwh
            ),
            "Rule-based answer (Gemini is unavailable)"
        )
