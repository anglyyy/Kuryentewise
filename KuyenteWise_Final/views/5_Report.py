import html
import re
from datetime import date

import streamlit as st
from utils.theme import STRETCH, room
from utils.banner import banner
from utils.estimator import build_table, total_kwh
from utils.ai_engine import recommendations

st.set_page_config(page_title="Report", page_icon="📄", layout="wide")
with room("title", "white"):
    banner("Downloadable Report", "Summary of your usage, prediction and recommendations.")

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

apps = st.session_state["appliances"]
if not apps:
    st.info("Add appliances on the home page, or load the demo data.")
    st.stop()

rate = st.session_state["rate"]
hist = st.session_state["history"]
table = build_table(apps, rate)
kwh = total_kwh(apps)
bill = kwh * rate
top3 = table.sort_values("Cost (PHP)", ascending=False).head(3)

# prediction
forecast = st.session_state["forecast"]
pred, method = forecast["kwh"], forecast["method"]
pred_bill = pred * rate

# tips: local ranked recommendation rules
tips = "\n".join(f"- **{x['appliance']}**: {x['action']} Estimated saving PHP {x['saved_php']:,.0f}/month." for x in recommendations(apps, rate))
tips_source = "Local ranked recommendation rules"

today = date.today()
today_str = f"{today:%B} {today.day}, {today.year}"
biggest = ", ".join(f"{r['Appliance']} (PHP {r['Cost (PHP)']:,.0f})" for _, r in top3.iterrows())


# ---------- Markdown ----------
def build_markdown() -> str:
    L = ["# KuryenteWise Report", f"Generated: {today_str}", "",
         "## 1. Appliance usage and estimated bill", f"Electricity rate: PHP {rate:g} per kWh", "",
         "| Appliance | Watts | Qty | Hours/day | kWh/month | Cost (PHP) |", "|---|---|---|---|---|---|"]
    for _, r in table.iterrows():
        L.append(f"| {r['Appliance']} | {r['Watts']} | {r['Qty']} | {r['Hours/day']:g} | "
                 f"{r['kWh/month']} | {r['Cost (PHP)']} |")
    L += ["", f"**Estimated monthly usage:** {kwh:,.1f} kWh", f"**Estimated monthly bill:** PHP {bill:,.2f}", "",
          f"**Biggest energy consumers:** {biggest}", "", "## 2. Bill history"]
    if hist:
        L += ["", "| Year | Month | Days | kWh | Bill (PHP) |", "|---:|---|---:|---:|---:|"]
        L += [f"| {x.get('year',2026)} | {MONTHS[x['month'] - 1]} | {x.get('days',30)} | {x['kwh']:,.1f} | {x['bill']:,.2f} |" for x in hist]
    else:
        L += ["", "No bill history entered."]
    L += ["", "## 3. Next-month prediction", f"Predicted usage: {pred:,.1f} kWh",
          f"Predicted bill: PHP {pred_bill:,.2f}", f"Method: {method}",
          f"{forecast['range_label']}: {forecast['low']:,.1f}–{forecast['high']:,.1f} kWh",
          f"Training source: {forecast['source']}", "",
          "## 4. Energy-saving recommendations", "", tips, "", f"*Source: {tips_source}*"]
    return "\n".join(L)


# ---------- HTML ----------
def inline_md(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", s)


def tips_to_html(md: str) -> str:
    out, in_list = [], False
    for line in md.splitlines():
        s = line.strip()
        if s.startswith(("- ", "* ")):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline_md(s[2:])}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            if s:
                out.append(f"<p>{inline_md(s)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def build_html() -> str:
    e = html.escape
    app_rows = "".join(
        f"<tr><td>{e(str(r['Appliance']))}</td><td>{r['Watts']}</td><td>{r['Qty']}</td><td>{r['Hours/day']:g}</td>"
        f"<td>{r['kWh/month']}</td><td>{r['Cost (PHP)']}</td></tr>" for _, r in table.iterrows())
    if hist:
        hist_html = ("<table><tr><th>Year</th><th>Month</th><th>Days</th><th>kWh</th><th>Bill (PHP)</th></tr>" + "".join(
            f"<tr><td>{x.get('year',2026)}</td><td>{MONTHS[x['month'] - 1]}</td><td>{x.get('days',30)}</td><td>{x['kwh']:,.1f}</td><td>{x['bill']:,.2f}</td></tr>"
            for x in hist) + "</table>")
    else:
        hist_html = "<p>No bill history entered.</p>"
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>KuryenteWise Report</title>
<style>
body{{font-family:'Segoe UI',Arial,sans-serif;max-width:820px;margin:24px auto;padding:0 16px;color:#1b2420;line-height:1.5}}
h1{{border-bottom:4px solid #2F80FF;padding-bottom:6px}} h2{{margin-top:28px;color:#0B1B3A}}
table{{border-collapse:collapse;width:100%;margin:8px 0;font-size:.95rem}}
th,td{{border:1px solid #ccd3cf;padding:6px 10px;text-align:left}} th{{background:#F4F4EE}}
.box{{background:#EAF2FF;border-left:4px solid #2F80FF;padding:8px 14px;margin:12px 0}}
.src{{color:#666;font-size:.85rem}} @media print{{body{{margin:0}}}}
</style></head><body>
<h1>KuryenteWise Report</h1><p>Generated: {today_str}</p>
<h2>1. Appliance usage and estimated bill</h2>
<p>Electricity rate: PHP {rate:g} per kWh</p>
<table><tr><th>Appliance</th><th>Watts</th><th>Qty</th><th>Hours/day</th><th>kWh/month</th><th>Cost (PHP)</th></tr>{app_rows}</table>
<div class="box"><b>Estimated monthly usage:</b> {kwh:,.1f} kWh<br><b>Estimated monthly bill:</b> PHP {bill:,.2f}</div>
<p><b>Biggest energy consumers:</b> {e(biggest)}</p>
<h2>2. Bill history</h2>{hist_html}
<h2>3. Next-month prediction</h2>
<p>Predicted usage: <b>{pred:,.1f} kWh</b><br>Predicted bill: <b>PHP {pred_bill:,.2f}</b><br>Method: {e(method)}<br>
{forecast['range_label']}: {forecast['low']:,.1f}–{forecast['high']:,.1f} kWh<br>Training source: {e(forecast['source'])}</p>
<h2>4. Energy-saving recommendations</h2>{tips_to_html(tips)}
<p class="src">Source: {e(tips_source)}</p>
</body></html>"""


md_text = build_markdown()
html_text = build_html()
csv_text = table.to_csv(index=False)

with room("download", "blue"):
    b = st.columns(3)
    b[0].download_button("Download report (HTML)", html_text, "kuryentewise_report.html", "text/html",
                         type="primary", **STRETCH)
    b[1].download_button("Download report (Markdown)", md_text, "kuryentewise_report.md", "text/markdown",
                         **STRETCH)
    b[2].download_button("Download appliance table (CSV)", csv_text, "kuryentewise_appliances.csv", "text/csv",
                         **STRETCH)
    st.caption("Tip: open the HTML file in your browser and choose Print > Save as PDF.")
    st.divider()

with room("preview", "white"):
    # on-screen preview
    st.header("KuryenteWise Report")
    st.caption(f"Generated: {today_str}")
    st.subheader("1. Appliance usage and estimated bill")
    st.write(f"Electricity rate: PHP {rate:g} per kWh")
    st.dataframe(table, hide_index=True, **STRETCH)
    st.markdown(f"**Estimated monthly usage:** {kwh:,.1f} kWh  \n**Estimated monthly bill:** PHP {bill:,.2f}")
    st.markdown(f"**Biggest energy consumers:** {biggest}")
    st.subheader("2. Bill history")
    if hist:
        st.dataframe([{"Year": x.get("year",2026), "Month": MONTHS[x["month"] - 1], "Days": x.get("days",30), "kWh": x["kwh"], "Bill (PHP)": x["bill"]} for x in hist],
                     hide_index=True, **STRETCH)
    else:
        st.info("No bill history yet. Add months on the Bill History page.")
    st.subheader("3. Next-month prediction")
    st.markdown(f"Predicted usage: **{pred:,.1f} kWh**  \nPredicted bill: **PHP {pred_bill:,.2f}**  \nMethod: {method}  \n{forecast['range_label']}: {forecast['low']:,.1f}–{forecast['high']:,.1f} kWh  \nTraining source: {forecast['source']}")
    st.subheader("4. Energy-saving recommendations")
    st.markdown(tips)
    st.caption(f"Source: {tips_source}")
