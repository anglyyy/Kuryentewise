"""Gemini-powered energy-saving tips, with a rule-based fallback so the demo never breaks."""
import streamlit as st


def _secret(key, default=""):
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


def _fallback_tips(table, rate):
    top = table.sort_values("kWh/month", ascending=False).head(3)
    tips = []
    for _, r in top.iterrows():
        save = r["kWh/month"] * 0.2 * rate
        tips.append(f"- **{r['Appliance']}** uses {r['kWh/month']} kWh/month. Cutting its use by 20% "
                    f"could save about PHP {save:,.0f} per month.")
    tips.append("- Unplug chargers and idle devices; set aircon to 24-25 C; clean fan and aircon filters.")
    return "\n".join(tips)


def get_tips(table, rate, predicted_kwh, language="English"):
    key = _secret("GEMINI_API_KEY")
    if not key or key.startswith("YOUR_"):
        return _fallback_tips(table, rate), "Rule-based tips (no Gemini key set)"
    try:
        from google import genai
        client = genai.Client(api_key=key)
        prompt = (
            f"You are an energy-saving advisor for a Filipino household. Reply in {language}.\n"
            f"Electricity rate: PHP {rate}/kWh. Predicted next-month use: {predicted_kwh:.0f} kWh.\n"
            f"Appliance usage table:\n{table.to_string(index=False)}\n\n"
            "Give 5 short, practical tips ranked by biggest savings. For each, estimate monthly savings in pesos. "
            "Use markdown bullets. No intro, no disclaimer."
        )
        resp = client.models.generate_content(model=_secret("GEMINI_MODEL", "gemini-2.5-flash"), contents=prompt)
        return resp.text, "Gemini AI"
    except Exception as e:  # network/quota/key problems
        return _fallback_tips(table, rate), f"Rule-based tips (Gemini unavailable: {type(e).__name__}: {e})"


# ---------- Chat ("typing bar") ----------
def _fallback_chat(question, table, rate, predicted_kwh):
    q = question.lower()
    # 1) question mentions a specific appliance
    for _, r in table.iterrows():
        words = [w for w in "".join(c if c.isalnum() else " " for c in r["Appliance"].lower()).split() if len(w) > 3]
        if any(w in q for w in words) or ("aircon" in r["Appliance"].lower() and " ac" in f" {q}"):
            per_hour = r["kWh/month"] / r["Hours/day"] * rate if r["Hours/day"] else 0
            return (f"**{r['Appliance']}** uses about **{r['kWh/month']} kWh/month** "
                    f"(PHP {r['Cost (PHP)']:,.0f}). Each hour less per day saves roughly "
                    f"**PHP {per_hour:,.0f}/month**. Try the What-If Simulator below to test it.")
    # 2) next-month bill / prediction
    if any(k in q for k in ["next month", "predict", "forecast", "magkano", "pila", "bill"]):
        return (f"Your predicted next-month usage is about **{predicted_kwh:,.0f} kWh**, which is "
                f"roughly **PHP {predicted_kwh * rate:,.0f}** at PHP {rate}/kWh.")
    # 3) saving tips
    if any(k in q for k in ["save", "tip", "reduce", "lower", "cut", "tipid", "mura", "bawas"]):
        return _fallback_tips(table, rate)
    return ("I can answer questions like:\n- *How can I lower my aircon cost?*\n- *What is my bill next month?*\n"
            "- *Which appliance uses the most power?*\n\n(Add a Gemini key for open-ended answers.)")


def chat_reply(question, table, rate, predicted_kwh, history, language="English"):
    key = _secret("GEMINI_API_KEY")
    if not key or key.startswith("YOUR_"):
        return _fallback_chat(question, table, rate, predicted_kwh), "Rule-based answer (no Gemini key set)"
    try:
        from google import genai
        client = genai.Client(api_key=key)
        convo = "\n".join(f"{m['role'].capitalize()}: {m['content']}" for m in history[-6:])
        prompt = (
            f"You are KuryenteWise, a friendly electricity-saving assistant for Filipino households. Reply in {language}, "
            "briefly (max 120 words), using pesos. Only discuss electricity, appliances, bills and saving energy.\n"
            f"Rate: PHP {rate}/kWh. Predicted next-month use: {predicted_kwh:.0f} kWh.\n"
            f"Household appliances:\n{table.to_string(index=False)}\n\n"
            f"Conversation so far:\n{convo}\nUser: {question}\nAssistant:"
        )
        resp = client.models.generate_content(model=_secret("GEMINI_MODEL", "gemini-2.5-flash"), contents=prompt)
        return resp.text, "Gemini AI"
    except Exception as e:
        return _fallback_chat(question, table, rate, predicted_kwh), f"Rule-based answer (Gemini unavailable: {type(e).__name__}: {e})"
