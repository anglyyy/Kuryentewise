"""Compatibility names for the non-generative household advisor."""
from utils.ai_engine import recommendations, answer


def get_tips(table, rate, predicted_kwh=None, language="English"):
    apps = [{"name": r["Appliance"], "watts": r["Watts"], "qty": r["Qty"], "hours": r["Hours/day"]}
            for _, r in table.iterrows()]
    tips = recommendations(apps, rate)
    return "\n".join(f"- **{x['appliance']}**: {x['action']} Saves about PHP {x['saved_php']:,.0f}/month." for x in tips), "Local recommendation rules"


def chat_reply(question, table, rate, predicted_kwh, history=None, language="English"):
    apps = [{"name": r["Appliance"], "watts": r["Watts"], "qty": r["Qty"], "hours": r["Hours/day"]}
            for _, r in table.iterrows()]
    forecast={"kwh":predicted_kwh,"low":predicted_kwh*.9,"high":predicted_kwh*1.1}
    return answer(question, apps, history or [], rate, forecast), "TF-IDF character n-gram + Logistic Regression"


def _fallback_tips(table, rate):
    return get_tips(table, rate)[0]
