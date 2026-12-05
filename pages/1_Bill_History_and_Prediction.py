import streamlit as st
import plotly.graph_objects as go
from utils.theme import STRETCH, hero, style_fig
from utils.estimator import total_kwh
from utils.state import INTERVIEW_BILL_NOTE, history_bill_basis
from models.predictor import predict_next, get_model

st.set_page_config(page_title="Bill History & Prediction", page_icon="📈", layout="wide")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

hero("Bill History & Prediction", "Log your past bills and let the model forecast next month.")
with st.form("add_hist", clear_on_submit=True):
    c = st.columns(4)
    mo = c[0].selectbox("Month", range(1, 13), format_func=lambda i: MONTHS[i - 1])
    kwh = c[1].number_input("kWh used", min_value=1.0, value=200.0)
    bill = c[2].number_input("Bill (PHP)", min_value=0.0, value=2600.0)
    c[3].write("")
    if c[3].form_submit_button("Add month", **STRETCH):
        h = [x for x in st.session_state["history"] if x["month"] != mo]
        h.append({"month": mo, "kwh": kwh, "bill": bill})
        st.session_state["history"] = h
        st.rerun()

hist = st.session_state["history"]
if not hist:
    st.info("Add at least 3 months for the ML forecast, or use **Load Demo Data** on the home page.")
    st.stop()

st.caption("Enter months in order (oldest first) so the forecast follows the right sequence.")
if any(x.get("bill_estimated") for x in hist):
    st.caption(INTERVIEW_BILL_NOTE)
st.dataframe([{"Month": MONTHS[x["month"] - 1], "kWh": x["kwh"], "Bill (PHP)": x["bill"],
               "Bill basis": history_bill_basis(x)} for x in hist],
             hide_index=True, **STRETCH)

est = total_kwh(st.session_state["appliances"])
pred, method = predict_next(hist, est)
rate = st.session_state["rate"]
c = st.columns(2)
c[0].metric("Predicted next-month usage", f"{pred:,.1f} kWh")
c[1].metric("Predicted next-month bill", f"PHP {pred * rate:,.2f}")
st.caption(f"Method: {method}")
st.session_state["predicted_kwh"] = pred

labels = [MONTHS[x["month"] - 1] for x in hist] + ["Next (pred.)"]
fig = go.Figure()
fig.add_scatter(x=labels[:-1], y=[x["kwh"] for x in hist], mode="lines+markers", name="Actual kWh")
fig.add_scatter(x=labels[-2:], y=[hist[-1]["kwh"], pred], mode="lines+markers", name="Forecast",
                line=dict(dash="dash"))
fig.update_layout(height=380, yaxis_title="kWh")
style_fig(fig)
st.plotly_chart(fig, **STRETCH)

with st.expander("Model evaluation (train/test split)"):
    name, _, metrics = get_model()
    st.write(f"Selected model: **{name}**")
    st.table(metrics)
    st.caption("Currently trained on synthetic data. Replace with a real dataset before the demo. "
               "The three interviewed households are used strictly as sample/validation cases, "
               "not as training data. The metrics above come from the synthetic train/test split, "
               "not from the interview cases.")
