"""Next-month kWh prediction.

Trains on SYNTHETIC household data by default (so the app runs anywhere).
The three interviewed households in data/household_interviews.csv are used strictly
as sample/validation cases, not as training data or as the synthetic evaluation set.
TODO (before demo): replace make_training_data() with the real dataset
(e.g. UCI Individual Household Electric Power Consumption aggregated to monthly kWh).
"""
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

# PH seasonality: hot months (Mar-Jun) use more aircon/fans
SEASON = {1: .93, 2: .95, 3: 1.05, 4: 1.12, 5: 1.15, 6: 1.08,
          7: 1.0, 8: .98, 9: .97, 10: .98, 11: .96, 12: 1.0}
FEATURES = ["month_sin", "month_cos", "lag1", "avg3", "appliance_est"]


def _features(next_month, lag1, avg3, appliance_est):
    ang = 2 * np.pi * next_month / 12
    return [np.sin(ang), np.cos(ang), lag1, avg3, appliance_est]


def make_training_data(n_households=1500, seed=42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n_households):
        base = rng.uniform(60, 600)
        est = base * rng.uniform(0.85, 1.15)
        start = int(rng.integers(1, 13))
        series = [base * SEASON[((start + i - 1) % 12) + 1] * rng.normal(1, 0.06) for i in range(8)]
        for i in range(3, 8):
            nm = ((start + i - 1) % 12) + 1
            rows.append(dict(zip(FEATURES, _features(nm, series[i - 1], np.mean(series[i - 3:i]), est)),
                             target=series[i]))
    return pd.DataFrame(rows)


@st.cache_resource(show_spinner="Training prediction model...")
def get_model():
    df = make_training_data()
    X_tr, X_te, y_tr, y_te = train_test_split(df[FEATURES], df["target"], test_size=0.2, random_state=1)
    candidates = {"Random Forest": RandomForestRegressor(n_estimators=120, random_state=1, n_jobs=-1),
                  "Linear Regression": LinearRegression()}
    best, metrics = None, {}
    for name, m in candidates.items():
        m.fit(X_tr, y_tr)
        p = m.predict(X_te)
        metrics[name] = {"MAE": round(mean_absolute_error(y_te, p), 2), "R2": round(r2_score(y_te, p), 3)}
        if best is None or metrics[name]["MAE"] < metrics[best[0]]["MAE"]:
            best = (name, m)
    return best[0], best[1], metrics


def predict_next(history: list[dict], appliance_est: float):
    """Return (predicted_kwh, method); three months are enough, including interview samples.

    Shorter histories fall back to the appliance estimate. History supplies prediction
    features only and never becomes training data.
    """
    if len(history) < 3:
        return appliance_est, "Appliance-based estimate (need 3+ months of history for ML forecast)"
    h = history[-3:]
    kwhs = [x["kwh"] for x in h]
    next_month = (h[-1]["month"] % 12) + 1
    name, model, _ = get_model()
    X = pd.DataFrame([_features(next_month, kwhs[-1], float(np.mean(kwhs)), appliance_est or float(np.mean(kwhs)))],
                     columns=FEATURES)
    return float(model.predict(X)[0]), f"ML forecast ({name})"
