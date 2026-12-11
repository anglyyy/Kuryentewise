"""Small, explainable energy analytics with no generative AI or external AI API."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

# Each phrase is an example for the supervised intent classifier.
TRAINING = {
 "biggest": ["biggest appliance", "which uses most power", "which appliance uses the most electricity", "largest electricity user", "highest kwh appliance", "what appliance costs the most", "which device has highest consumption", "most expensive appliance in my bill", "unsa ang pinakadako konsumo", "unsa pinaka dako og gamit nga kuryente", "pinakadako kumonsumo sa balay", "unsay appliance kusog mogamit", "unsa ang pinakadako gasto sa kuryente", "alin ang pinakamalakas kumonsumo", "anong appliance ang pinakamalaki ang konsumo", "pinakamataas na gamit na appliance", "alin ang pinakamalaking gastos na gamit", "which one is my biggest energy user"],
 "appliance": ["ref cost", "how much does my ac use", "pila konsumo ref", "konsumo ng aircon", "tell me about my refrigerator", "how much for fan", "how much electricity does my refrigerator use", "how many kwh does my air conditioner use", "cost of running my rice cooker", "monthly power for my washing machine", "how much does the fan cost per month", "pila gasto sa ref", "pila konsumo sa aircon", "unsa konsumo sa akong refrigerator", "pila kwh sa akong electric fan", "magkano konsumo ng ref", "magkano ang aircon kada buwan", "gastos ng rice cooker", "how much power for my laptop", "how much does my appliance use"],
 "forecast": ["next month bill", "forecast my usage", "pila sunod bulan", "magkano next month", "predict bill", "unsa akong forecast", "estimate my next monthly bill", "predict my next electricity bill", "how much will i use next month", "next billing period estimate", "forecast next month's kwh", "unsa bayran sunod buwan", "tagna sa sunod nga bill", "pila kaha sunod bill", "magkano kaya ang bill sa susunod na buwan", "tantya sa konsumo sa susunod na buwan", "predict my future usage", "what is my bill forecast"],
 "save": ["how can i save", "tips to reduce bill", "unsaon pag tipid", "paano makatipid", "bawas kuryente", "reduce my electricity", "give me energy saving tips", "how do i lower my monthly bill", "ways to use less power", "help me save money on electricity", "unsaon pagminus sa konsumo", "mga tip para makamenos kuryente", "unsaon pag tipid sa kuryente", "paano bawasan ang konsumo", "tips para makatipid sa kuryente", "paano pababain ang bill", "how to cut my energy use", "recommend ways to save"],
 "anomaly": ["is my bill unusual", "check anomaly", "ngano nisaka akong bill", "bakit tumaas bill", "sus kadako sa singil", "find unusual usage", "is this month's usage abnormal", "check my bills for a spike", "did my electricity rate change unusually", "find a strange reading", "naa bay talagsaon nga konsumo", "ngano lahi akong bill karon", "susihon ang abnormal nga bayranan", "may kakaiba ba sa konsumo ko", "bakit biglang tumaas ang kuryente", "suriin kung may kakaibang singil", "look for a sudden increase", "flag irregular electricity use"],
 "total": ["total usage", "overall kwh", "pila tanan kwh", "magkano lahat", "total bill amount", "my household total", "sum of all recorded kwh", "how much electricity have i used in total", "total kwh across my bills", "add up my bill usage", "kinatibuk-ang konsumo", "pila tanan nakong konsumo", "total nga kwh nako", "kabuuang kuryenteng nagamit", "magkano lahat ng mga bill", "kabuuang konsumo ko", "all time electricity total", "sum my monthly readings"],
 "help": ["help", "what can you do", "unsa imong mahimo", "paano gamitin ito", "how to ask", "tabang", "what questions can i ask", "how can you help with my electricity", "show me supported questions", "explain how to use the app", "tabangi ko unsaon paggamit", "unsa akong ipangutana", "unsaon paggamit ani nga app", "paano gamitin ang KuryenteWise", "anong tanong ang pwede ko itanong", "tulong sa paggamit ng app", "instructions for this advisor", "what topics can you answer"],
 "other": ["tell me a joke", "weather today", "who won the game", "write my essay", "what is the capital", "good morning", "tell me a story", "what is the time", "book me a flight", "who is the president", "unsa ang lami nga pagkaon", "asa ko makapalit og sapatos", "unsa ang panahon karon", "kinsay modaog sa duwa", "saan ang pinakamalapit na mall", "anong ulam mamaya", "write a poem for me", "how do i fix my car"]}


def _classifier():
    x, y = [], []
    for label, phrases in TRAINING.items():
        x.extend(phrases); y.extend([label] * len(phrases))
    return make_pipeline(TfidfVectorizer(analyzer="char", ngram_range=(2, 5), lowercase=True),
                         LogisticRegression(max_iter=1000, random_state=42)), x, y


def chat_accuracy():
    model, x, y = _classifier()
    return float(cross_val_score(model, x, y, cv=3).mean())


def recommendations(appliances, rate):
    actions = []
    for app in appliances:
        name = app["name"].lower()
        if any(t in name for t in ("aircon", "air conditioner", "ac ")):
            hours_cut, pct = 1.0, None
            action = "Use it one hour less each day and set the thermostat to 24–25°C."
        elif "refrigerator" in name or name in ("ref", "fridge"):
            hours_cut, pct = None, .08
            action = "Keep door openings brief and clean the coils; estimate an 8% reduction."
        elif "fan" in name:
            hours_cut, pct = .5, None
            action = "Turn it off when the room is empty; reduce use by 30 minutes daily."
        elif "light" in name or "bulb" in name:
            hours_cut, pct = 1.0, None
            action = "Switch it off when the room is empty; reduce use by one hour daily."
        else:
            hours_cut, pct = None, .10
            action = "Reduce daily use by about 10% where practical."
        current = app["watts"] * app["qty"] * app["hours"] * 30 / 1000
        saved = (app["watts"] * app["qty"] * min(app["hours"], hours_cut) * 30 / 1000
                 if hours_cut is not None else current * pct)
        actions.append({"appliance": app["name"], "action": action,
                        "saved_kwh": round(saved, 2), "saved_php": round(saved * rate, 2)})
    return sorted(actions, key=lambda row: row["saved_php"], reverse=True)


def detect_anomalies(history, appliances, rate):
    alerts = []
    rows = sorted(history, key=lambda x: (x.get("year", 0), x["month"]))
    values = np.array([float(r["kwh"]) * 30 / float(r.get("days", 30)) for r in rows])
    if len(values) >= 3:
        median = float(np.median(values)); mad = float(np.median(np.abs(values - median)))
        if mad >= 0:
            for row, val in zip(rows, values):
                z = (.6745 * (val - median) / mad) if mad > 0 else (0 if val == median else float("inf"))
                if abs(z) >= 2.5:
                    alerts.append(f"{row.get('year','')} month {row['month']}: usage is unusual (robust z-score {z:.1f}).")
    prices = [float(r["bill"]) / float(r["kwh"]) for r in rows if r.get("kwh")]
    if prices:
        mid = float(np.median(prices))
        for row in rows:
            price = float(row["bill"]) / float(row["kwh"]) if row.get("kwh") else 0
            if mid and abs(price-mid)/mid > .15:
                alerts.append(f"Month {row['month']}: PHP per kWh differs by more than 15% from your median.")
                break
    estimate = sum(a["watts"]*a["qty"]*a["hours"]*30/1000 for a in appliances)
    if values.size and estimate:
        recent = float(np.mean(values[-3:]))
        if abs(estimate-recent)/recent > .30:
            alerts.append("Your appliance estimate differs from recent bills by more than 30%.")
    return alerts


def dashboard_insights(history):
    rows = sorted(history, key=lambda x: (x.get("year", 0), x["month"]))
    if not rows: return []
    insights = []
    kwh = [float(r["kwh"]) * 30 / float(r.get("days", 30)) for r in rows]
    if len(kwh)>1:
        change=(kwh[-1]-kwh[-2])/kwh[-2]*100 if kwh[-2] else 0
        insights.append(f"Usage changed {change:+.1f}% from the previous bill.")
        slope=np.polyfit(np.arange(len(kwh)), kwh, 1)[0]
        insights.append(f"Long-term trend is {slope:+.1f} kWh per billing month.")
        prices=[float(r["bill"])/float(r["kwh"]) for r in rows if r.get("kwh")]
        if len(prices)>1: insights.append(f"PHP per kWh changed {prices[-1]-prices[-2]:+.2f} from the previous bill.")
        prior=[kwh[i] for i in range(len(rows)) if rows[i]["month"] in (3,4,5,6)]
        other=[kwh[i] for i in range(len(rows)) if rows[i]["month"] not in (3,4,5,6)]
        if prior and other: insights.append(f"Hot-season average is {np.mean(prior):.1f} kWh; other months average {np.mean(other):.1f} kWh.")
    return insights


def answer(question, appliances, history, rate, forecast):
    model, x, y = _classifier()
    model.fit(x, y)
    intent = model.predict([question])[0]
    q=question.casefold()
    norm=" "+" ".join("ref" if w in ("ref","refrigerator","fridge") else "ac" if w in ("ac","aircon") else w for w in q.split())+" "
    if intent == "other": return "I can help with your electricity use, bills, forecast, unusual changes, or saving tips."
    if intent == "help": return "Ask which appliance uses the most, a specific appliance's cost, next month's estimate, saving tips, unusual bills, or total use."
    if intent == "biggest" and appliances:
        top=max(appliances,key=lambda a:a["watts"]*a["qty"]*a["hours"])
        amount=top["watts"]*top["qty"]*top["hours"]*30/1000
        return f"{top['name']} is the largest estimated user at {amount:.1f} kWh/month (PHP {amount*rate:,.0f})."
    if intent == "appliance":
        match=next((a for a in appliances if any(token in norm for token in (" "+a["name"].casefold()+" ",))), None)
        if not match: match=next((a for a in appliances if ("ref" in norm and "refrigerator" in a["name"].casefold()) or ("ac" in norm and "aircon" in a["name"].casefold())),None)
        if match:
            k=match["watts"]*match["qty"]*match["hours"]*30/1000
            return f"{match['name']} is estimated at {k:.1f} kWh/month, or PHP {k*rate:,.2f}."
    if intent == "forecast": return f"Your next bill estimate is {forecast['kwh']:.1f} kWh (PHP {forecast['kwh']*rate:,.2f}); range {forecast['low']:.1f}–{forecast['high']:.1f} kWh."
    if intent == "total":
        total=sum(float(r["kwh"]) for r in history)
        return f"Your recorded bills total {total:.1f} kWh across {len(history)} billing periods."
    if intent == "anomaly":
        found=detect_anomalies(history,appliances,rate)
        return "\n".join(found) if found else "I found no flagged changes in the bills and appliance estimate you entered."
    tips=recommendations(appliances,rate)
    return "\n".join(f"{r['appliance']}: {r['action']} Estimated saving: {r['saved_kwh']:.1f} kWh / PHP {r['saved_php']:.0f} monthly." for r in tips[:3]) or "Add appliances to see household-specific tips."
