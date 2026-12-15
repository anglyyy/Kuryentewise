"""Small, explainable energy analytics with no generative AI or external AI API."""
import re

import numpy as np
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

from utils.catalog import upgrade_options
from utils.estimator import duty_cycle, total_kwh
from utils.tou import shift_savings

# Each phrase is an example for the supervised intent classifier.
TRAINING = {
 "biggest": ["biggest appliance", "which uses most power", "which appliance uses the most electricity", "largest electricity user", "highest kwh appliance", "what appliance costs the most", "which device has highest consumption", "most expensive appliance in my bill", "unsa ang pinakadako konsumo", "unsa pinaka dako og gamit nga kuryente", "pinakadako kumonsumo sa balay", "unsay appliance kusog mogamit", "unsa ang pinakadako gasto sa kuryente", "alin ang pinakamalakas kumonsumo", "anong appliance ang pinakamalaki ang konsumo", "pinakamataas na gamit na appliance", "alin ang pinakamalaking gastos na gamit", "which one is my biggest energy user"],
 "appliance": ["ref cost", "how much does my ac use", "pila konsumo ref", "konsumo ng aircon", "tell me about my refrigerator", "how much for fan", "how much electricity does my refrigerator use", "how many kwh does my air conditioner use", "cost of running my rice cooker", "monthly power for my washing machine", "how much does the fan cost per month", "pila gasto sa ref", "pila konsumo sa aircon", "unsa konsumo sa akong refrigerator", "pila kwh sa akong electric fan", "magkano konsumo ng ref", "magkano ang aircon kada buwan", "gastos ng rice cooker", "how much power for my laptop", "how much does my appliance use", "how much is my tv", "how much does my television use", "how much is my washing machine", "how much is my aircon", "how much is my ref", "how much is my laptop", "pila konsumo sa tv", "pila gasto sa akong washing machine", "magkano konsumo ng tv", "magkano ang laptop kada buwan"],
 "forecast": ["next month bill", "forecast my usage", "pila sunod bulan", "magkano next month", "predict bill", "unsa akong forecast", "estimate my next monthly bill", "predict my next electricity bill", "how much will i use next month", "next billing period estimate", "forecast next month's kwh", "unsa bayran sunod buwan", "tagna sa sunod nga bill", "pila kaha sunod bill", "magkano kaya ang bill sa susunod na buwan", "tantya sa konsumo sa susunod na buwan", "predict my future usage", "what is my bill forecast"],
 "save": ["how can i save", "tips to reduce bill", "unsaon pag tipid", "paano makatipid", "bawas kuryente", "reduce my electricity", "give me energy saving tips", "how do i lower my monthly bill", "ways to use less power", "help me save money on electricity", "unsaon pagminus sa konsumo", "mga tip para makamenos kuryente", "unsaon pag tipid sa kuryente", "paano bawasan ang konsumo", "tips para makatipid sa kuryente", "paano pababain ang bill", "how to cut my energy use", "recommend ways to save"],
 "anomaly": ["is my bill unusual", "check anomaly", "ngano nisaka akong bill", "bakit tumaas bill", "sus kadako sa singil", "find unusual usage", "is this month's usage abnormal", "check my bills for a spike", "did my electricity rate change unusually", "find a strange reading", "naa bay talagsaon nga konsumo", "ngano lahi akong bill karon", "susihon ang abnormal nga bayranan", "may kakaiba ba sa konsumo ko", "bakit biglang tumaas ang kuryente", "suriin kung may kakaibang singil", "look for a sudden increase", "flag irregular electricity use"],
 "bill": ["how much is my current bill", "what is my latest bill", "how much did i pay this month", "my bill this month", "current electricity bill", "how much was my last bill", "pila akong bayad karong bulan", "pila akong bill karon", "pila ang bayranan karong bulana", "pila akong gibayran sa miaging bill", "pila akong kuryente karong bulan", "magkano bill ko ngayong buwan", "magkano ang huling bill ko", "magkano binayaran ko ngayong buwan", "magkano kuryente ko ngayon", "latest bill amount", "this month's bill", "ilan ang bayarin ko ngayong buwan"],
 "total": ["total usage", "overall kwh", "pila tanan kwh", "magkano lahat", "total bill amount", "my household total", "sum of all recorded kwh", "how much electricity have i used in total", "total kwh across my bills", "add up my bill usage", "kinatibuk-ang konsumo", "pila tanan nakong konsumo", "total nga kwh nako", "kabuuang kuryenteng nagamit", "magkano lahat ng mga bill", "kabuuang konsumo ko", "all time electricity total", "sum my monthly readings"],
 "help": ["help", "what can you do", "unsa imong mahimo", "paano gamitin ito", "how to ask", "tabang", "what questions can i ask", "how can you help with my electricity", "show me supported questions", "explain how to use the app", "tabangi ko unsaon paggamit", "unsa akong ipangutana", "unsaon paggamit ani nga app", "paano gamitin ang KuryenteWise", "anong tanong ang pwede ko itanong", "tulong sa paggamit ng app", "instructions for this advisor", "what topics can you answer"],
 "upgrade": ["should i replace my aircon", "which aircon model is most efficient", "is it worth buying an inverter aircon", "what is the best energy efficient refrigerator", "recommend a more efficient fan", "upgrade my old appliance", "which model has the best energy label", "replace my old aircon to save", "ano ang pinaka matipid na aircon", "dapat ko bang palitan ang aircon ko", "anong ref ang pinaka tipid sa kuryente", "mas matipid na electric fan", "unsa nga aircon ang pinaka tipid", "angay ba nako ilisan akong aircon", "unsa nga modelo ang mas tipid", "pili og mas efficient nga ref", "what should i buy to lower my bill", "star rating recommendation for my appliances"],
 "best_time": ["what time is best to use the washing machine", "when should i run the washer", "best time to use my iron", "when is the cheapest time to use appliances", "anong oras magandang maglaba", "kailan dapat gamitin ang washing machine", "anong oras gamitin ang plantsa", "kanus-a maayo mogamit sa washing machine", "unsa nga oras gamiton ang washing machine", "kanus-a gamiton ang plantsa", "best time to use rice cooker", "what time should i run my appliance"],
 "other": ["tell me a joke", "weather today", "who won the game", "write my essay", "what is the capital", "good morning", "tell me a story", "what is the time", "book me a flight", "who is the president", "unsa ang lami nga pagkaon", "asa ko makapalit og sapatos", "unsa ang panahon karon", "kinsay modaog sa duwa", "saan ang pinakamalapit na mall", "anong ulam mamaya", "write a poem for me", "how do i fix my car"]}


def _classifier():
    x, y = [], []
    for label, phrases in TRAINING.items():
        x.extend(phrases); y.extend([label] * len(phrases))
    return make_pipeline(TfidfVectorizer(analyzer="char", ngram_range=(2, 5), lowercase=True),
                         LogisticRegression(C=10, max_iter=1000, random_state=42)), x, y


# Below this top-class probability the advisor asks the user to rephrase.
CONFIDENCE_THRESHOLD = 0.4
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]
UNSURE_REPLY = ("I'm not sure what you mean. Try asking about your biggest appliance, a specific appliance's cost, "
                "next month's forecast, saving tips, unusual bills, or total use.")

# Common household nicknames, matched case-insensitively on word boundaries.
APPLIANCE_ALIASES = {
    "aircon": re.compile(r"\b(ac|a/c|aircon|aircons|air[\s-]?con|air[\s-]?conditioner|airconditioner|air[\s-]?conditioning)\b"),
    "refrigerator": re.compile(r"\b(ref|refs|fridge|fridges|refrigerator|refrigerators|ref's)\b"),
}
# Words too generic to identify an appliance on their own.
_GENERIC_WORDS = {"electric", "the", "and", "with", "in", "hp", "my", "stand", "window", "inverter",
                  "type", "small", "large", "big", "unit", "set", "of", "for", "per"}


@st.cache_resource(show_spinner=False)
def train_classifier():
    """Fit the intent model once per server process."""
    model, x, y = _classifier()
    return model.fit(x, y)


@st.cache_resource(show_spinner=False)
def chat_accuracy():
    model, x, y = _classifier()
    return float(cross_val_score(model, x, y, cv=3).mean())


def classify(question):
    """Return (intent, confidence) from the cached classifier."""
    model = train_classifier()
    probabilities = model.predict_proba([question])[0]
    best = int(np.argmax(probabilities))
    return str(model.classes_[best]), float(probabilities[best])


def appliance_kinds(text):
    """Canonical kinds ("aircon", "refrigerator") named in text, e.g. "AC" or "fridge"."""
    folded = str(text).casefold()
    return {kind for kind, pattern in APPLIANCE_ALIASES.items() if pattern.search(folded)}


def _words(text):
    return {w for w in re.findall(r"[a-z]+", str(text).casefold()) if len(w) >= 2 and w not in _GENERIC_WORDS}


def find_appliance(question, appliances):
    """Match a question to one of the user's appliances by name, alias or distinctive word."""
    folded = " " + " ".join(re.findall(r"[\w/']+", question.casefold())) + " "
    for app in appliances:
        if " " + " ".join(re.findall(r"[\w/']+", app["name"].casefold())) + " " in folded:
            return app
    kinds = appliance_kinds(question)
    if kinds:
        # An alias such as "ac" decides the kind; don't fall back to loose word overlap.
        return next((a for a in appliances if appliance_kinds(a["name"]) & kinds), None)
    words = _words(question)
    return next((a for a in appliances if _words(a["name"]) & words), None)


def period_label(row):
    """'2026 June' style label for a bill row (year omitted if missing)."""
    month = MONTH_NAMES[int(row["month"]) - 1]
    return f"{row['year']} {month}" if row.get("year") else month


def recommendations(appliances, rate):
    actions = []
    for app in appliances:
        name = app["name"].lower()
        kinds = appliance_kinds(name)
        if "aircon" in kinds:
            hours_cut, pct = 1.0, None
            action = "Use it one hour less each day and set the thermostat to 24–25°C."
        elif "refrigerator" in kinds:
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
        current = _monthly_kwh(app)
        saved = (_monthly_kwh({**app, "hours": min(app["hours"], hours_cut)})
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
        for row, val in zip(rows, values):
            if mad > 0:
                z = .6745 * (val - median) / mad
                if abs(z) >= 2.5:
                    alerts.append(f"{period_label(row)}: usage is unusual (robust z-score {z:.1f}).")
            elif median > 0 and abs(val - median) / median > .25:
                # Most bills are identical, so MAD is 0; use a plain percentage rule instead.
                change = (val - median) / median * 100
                alerts.append(f"{period_label(row)}: usage is {abs(change):.0f}% "
                              f"{'above' if change > 0 else 'below'} your typical bill.")
    prices = [float(r["bill"]) / float(r["kwh"]) for r in rows if r.get("kwh")]
    if prices:
        mid = float(np.median(prices))
        for row in rows:
            price = float(row["bill"]) / float(row["kwh"]) if row.get("kwh") else 0
            if mid and abs(price-mid)/mid > .15:
                alerts.append(f"{period_label(row)}: PHP per kWh differs by more than 15% from your median.")
                break
    estimate = total_kwh(appliances)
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


def _monthly_kwh(app):
    return app["watts"] * app["qty"] * app["hours"] * 30 * duty_cycle(app["name"]) / 1000


# Words that clearly ask for saving advice, even inside a long sentence.
SAVE_WORDS = re.compile(r"\b(save|saving|savings|tipid|makatipid|pagtipid|reduce|lower|bawas|bawasan|pagminus|makamenos)\b")
MENTIONS = {
    "aircon": APPLIANCE_ALIASES["aircon"], "refrigerator": APPLIANCE_ALIASES["refrigerator"],
    "electric fan": re.compile(r"\b(fan|fans|electric ?fan)\b"), "laptop": re.compile(r"\blaptops?\b"),
    "desktop computer": re.compile(r"\b(pc|pcs|desktop|desktops|computer|computers)\b"),
    "TV": re.compile(r"\b(tv|tvs|television)\b"), "rice cooker": re.compile(r"\brice ?cooker\b"),
    "washing machine": re.compile(r"\bwashing( machine)?\b"),
}


# Words that clearly ask about replacing or buying a more efficient appliance.
UPGRADE_WORDS = re.compile(r"\b(upgrade|replace|replacement|palitan|ilisan|energy label|star rating|more efficient|mas efficient|mas matipid|best model|which model|inverter model)\b")
BEST_TIME_WORDS = re.compile(r"\b(best time|what time|when .*\b(use|run)|anong oras|oras.*gamit|kailan.*(gamit|run)|kanus-a.*gamit|unsa nga oras)\b")


def _upgrade_reply(appliances, rate):
    options = upgrade_options(appliances, rate)
    if not options:
        return ("I found no clearly better labelled model for the appliances in your list. "
                "I can compare aircons, fans and refrigerators with the DOE energy-label catalog.")
    lines = []
    for o in options[:3]:
        lines.append(f"{o['appliance']}: the DOE-labelled {o['brand']} {o['model']} "
                     f"(label {o['control_no']}) could save about {o['saved_kwh']:.1f} kWh / PHP {o['saved_php']:,.0f} a month. {o['note']}")
    lines.append("Savings are estimates from DOE label data and your own hours; check price and payback before buying.")
    return "\n\n".join(lines)


def _saving_reply(appliances, rate):
    tips = recommendations(appliances, rate)
    return "\n\n".join(f"{r['appliance']}: {r['action']} Estimated saving: {r['saved_kwh']:.1f} kWh / PHP {r['saved_php']:.0f} monthly." for r in tips[:3]) or "Add appliances to see household-specific tips."


def _several_appliances(question, appliances, rate):
    """Answer a message that names two or more kinds of appliance, or return None."""
    folded = question.casefold()
    named = [(kind, pattern) for kind, pattern in MENTIONS.items() if pattern.search(folded)]
    if len(named) < 2:
        return None
    lines, missing, total = [], [], 0.0
    for kind, pattern in named:
        matches = [a for a in appliances if pattern.search(a["name"].casefold())]
        if not matches:
            missing.append(kind)
        for app in matches:
            kwh = _monthly_kwh(app)
            total += kwh
            lines.append(f"{app['name']} (x{app['qty']}): {kwh:.1f} kWh, PHP {kwh * rate:,.2f} a month")
    if lines:
        lines.append(f"Together: {total:.1f} kWh, PHP {total * rate:,.2f} a month, based on your saved list.")
    if missing:
        lines.append(f"Not in your list yet: {', '.join(missing)}. Add them on Home so I can count them.")
    return "\n\n".join(lines)


def _flat_rate_time_reply(app, rate):
    """Best-time advice for one appliance when every hour costs the same."""
    hourly = app["watts"] * app["qty"] * duty_cycle(app["name"]) / 1000
    cost = f"{app['name']} uses about {hourly:.2f} kWh (PHP {hourly * rate:,.2f}) per hour of use."
    if "aircon" in appliance_kinds(app["name"]):
        return (f"Best time for {app['name']}: evening to early morning, when it is cooler outside and the unit "
                f"works less to cool the room. From about 11 AM to 3 PM it usually works hardest, so use a fan then "
                f"if it is comfortable enough. {cost} Your rate is flat, so the hour does not change the price per kWh; "
                f"you save by using less. Set it to 24–25°C, close doors and curtains, and set a timer.")
    return (f"Your rate is flat, so {app['name']} costs the same per kWh at any hour, so shifting hours has no estimated peso savings. {cost} "
            f"To save, shorten how long you run it.")


def answer(question, appliances, history, rate, forecast, tou_bands=None):
    if BEST_TIME_WORDS.search(question.casefold()):
        match = find_appliance(question, appliances)
        if not match:
            return "Add the appliance on Home first. Without time-of-use rates, I can share comfort and load tips but cannot estimate peso savings."
        if not tou_bands:
            return _flat_rate_time_reply(match, rate)
        result = shift_savings(match, tou_bands, rate)
        if result is None:
            return f"{match['name']} is not marked shiftable. Choose a flexible appliance in Home to compare time-of-use bands."
        return (f"Estimated time-of-use saving for {match['name']}: PHP {result['savings_php_month']:.2f} per 30-day month "
                f"if moved to {result['cheapest_band']}. Assumes your entered start hour, runtime and band rates.")
    if UPGRADE_WORDS.search(question.casefold()):
        return _upgrade_reply(appliances, rate)
    if SAVE_WORDS.search(question.casefold()):
        return _saving_reply(appliances, rate)
    several = _several_appliances(question, appliances, rate)
    if several:
        return several
    intent, confidence = classify(question)
    if confidence < CONFIDENCE_THRESHOLD:
        return UNSURE_REPLY
    if intent == "other": return "I can help with your electricity use, bills, forecast, unusual changes, or saving tips."
    if intent == "upgrade": return _upgrade_reply(appliances, rate)
    if intent == "help": return "Ask which appliance uses the most, a specific appliance's cost, your latest bill, next month's estimate, saving tips, unusual bills, or total use."
    if intent == "biggest":
        if not appliances:
            return "Add your appliances on Home first, then I can tell you which one uses the most."
        top = max(appliances, key=_monthly_kwh)
        amount = _monthly_kwh(top)
        return f"{top['name']} is the largest estimated user at {amount:.1f} kWh/month (PHP {amount*rate:,.0f})."
    if intent == "appliance":
        match = find_appliance(question, appliances)
        if not match:
            return "I don't see that appliance in your list. Add it on Home first."
        k = _monthly_kwh(match)
        return f"{match['name']} is estimated at {k:.1f} kWh/month, or PHP {k*rate:,.2f}."
    if intent == "forecast": return f"Your next bill estimate is {forecast['kwh']:.1f} kWh (PHP {forecast['kwh']*rate:,.2f}); range {forecast['low']:.1f}–{forecast['high']:.1f} kWh."
    if intent == "bill":
        if not history:
            return "Add your bills on Bill History first, then I can show your latest bill."
        latest = max(history, key=lambda x: (int(x.get("year", 0)), int(x["month"])))
        return (f"Your latest bill ({period_label(latest)}) was PHP {float(latest['bill']):,.2f} "
                f"for {float(latest['kwh']):,.1f} kWh over {int(latest.get('days', 30))} days.")
    if intent == "total":
        total=sum(float(r["kwh"]) for r in history)
        return f"Your recorded bills total {total:.1f} kWh across {len(history)} billing periods."
    if intent == "anomaly":
        found=detect_anomalies(history,appliances,rate)
        return "\n".join(found) if found else "I found no flagged changes in the bills and appliance estimate you entered."
    return _saving_reply(appliances, rate)