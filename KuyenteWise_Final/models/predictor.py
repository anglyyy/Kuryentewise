"""Household-level bill forecasting with a synthetic fallback for training."""
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

FEATURES = ["month_sin", "month_cos", "lag1", "lag2", "lag3", "avg3", "trend", "appliance_est"]
DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "collected_bills.csv"


def _scale_bill(value, days):
    return float(value) * 30 / float(days)


def _features(month, previous, appliance_est):
    last = list(previous[-3:])
    while len(last) < 3:
        last.insert(0, last[0] if last else float(appliance_est))
    angle = 2 * np.pi * month / 12
    return [np.sin(angle), np.cos(angle), *last[::-1], float(np.mean(last)),
            float(last[0] - last[-1]), float(appliance_est)]


def _appliance_estimate(row, prior_values):
    """Use the household's own appliance estimate, as the app does at prediction time.

    Collected CSVs may omit ``appliance_est``; only then fall back to the 3-bill mean.
    """
    value = row.get("appliance_est") if hasattr(row, "get") else None
    if value is not None and pd.notna(value) and float(value) > 0:
        return float(value)
    return float(np.mean(prior_values))


def _rows_from_series(frame, min_prior=3):
    """Feature rows from consecutive months. min_prior=3 is the normal rule; the small
    surveyed-household set uses min_prior=1 (missing lags are padded by _features)."""
    rows = []
    for household, group in frame.groupby("household_id"):
        group = group.sort_values(["year", "month"])
        vals = group["kwh_30d"].tolist()
        months = group["month"].tolist()
        for i in range(min_prior, len(group)):
            # Only create targets when all prior months are consecutive.
            lo = max(0, i - 3)
            prior = group.iloc[lo:i+1]
            dates = prior["year"].to_numpy() * 12 + prior["month"].to_numpy()
            if not np.all(np.diff(dates) == 1):
                continue
            x = _features(months[i], vals[lo:i], _appliance_estimate(group.iloc[i], vals[lo:i]))
            rows.append({"household_id": household, **dict(zip(FEATURES, x)), "target": vals[i]})
    return pd.DataFrame(rows)


def _synthetic_data(n_households=300, seed=42):
    """Simulated households with their own trend direction and an imperfect appliance estimate."""
    rng = np.random.default_rng(seed)
    records = []
    for household in range(n_households):
        # Log-uniform from 10 to 900 kWh so single-room tenants and large homes are both covered.
        base = float(np.exp(rng.uniform(np.log(10), np.log(900))))
        # Each household drifts its own way (-2% to +2% a month) so the model learns
        # to follow the recent direction instead of assuming bills always grow.
        trend = rng.uniform(-.02, .02)
        # A self-reported appliance list is never exact: 60%–140% of real usage.
        appliance_est = base * rng.uniform(.6, 1.4)
        start_year, start_month = 2024, int(rng.integers(1, 13))
        for i in range(12):
            month_index = (start_month - 1 + i) % 12 + 1
            year = start_year + (start_month - 1 + i) // 12
            seasonal = 1 + .12 * np.sin(2 * np.pi * month_index / 12)
            value = base * seasonal * (1 + trend * i) * rng.normal(1, .06)
            records.append({"household_id": household, "year": year, "month": month_index,
                            "days": int(rng.integers(29, 33)), "kwh": value,
                            "appliance_est": appliance_est})
    return pd.DataFrame(records)


SYNTHETIC_SOURCE = "Synthetic training data (collected bills unavailable or too short)"
SURVEY_DIR = Path(__file__).resolve().parents[1] / "data" / "households"


def is_synthetic(source):
    return str(source).startswith("Synthetic")


def _surveyed_frame():
    """Bills of the 22 surveyed households with each household's own appliance estimate."""
    bills, summary = SURVEY_DIR / "household_bills.csv", SURVEY_DIR / "households.csv"
    if not (bills.exists() and summary.exists()):
        return None
    frame = pd.read_csv(bills).merge(
        pd.read_csv(summary)[["household_id", "appliance_est_kwh"]].rename(columns={"appliance_est_kwh": "appliance_est"}),
        on="household_id", how="left")
    frame["kwh_30d"] = frame.kwh * 30 / frame.days
    return frame


def load_training_data():
    if DATA_FILE.exists():
        raw = pd.read_csv(DATA_FILE)
        required = {"household_id", "year", "month", "days", "kwh"}
        if required.issubset(raw.columns):
            raw = raw.dropna(subset=list(required)).copy()
            raw["kwh_30d"] = raw.apply(lambda r: _scale_bill(r.kwh, r.days), axis=1)
            rows = _rows_from_series(raw)
            if not rows.empty and rows["household_id"].nunique() >= 5 and len(rows) >= 30:
                return rows, "Real collected bills (normalized to 30 days)"
    raw = _synthetic_data()
    raw["kwh_30d"] = raw.apply(lambda r: _scale_bill(r.kwh, r.days), axis=1)
    synthetic = _rows_from_series(raw)
    survey = _surveyed_frame()
    real = _rows_from_series(survey, min_prior=1) if survey is not None else pd.DataFrame()
    if real.empty:
        return synthetic, SYNTHETIC_SOURCE
    # Real and simulated households share one table; ids become text so the household split matches both.
    mixed = pd.concat([synthetic, real], ignore_index=True)
    mixed["household_id"] = mixed["household_id"].astype(str)
    return mixed, (f"Synthetic training data plus {len(real)} real rows from "
                   f"{real.household_id.nunique()} surveyed households")


def _split_households(df):
    ids = np.array(sorted(df.household_id.unique(), key=str))
    rng = np.random.default_rng(42)
    rng.shuffle(ids)
    a, b = max(1, int(len(ids) * .6)), max(2, int(len(ids) * .8))
    train_ids, val_ids, test_ids = ids[:a], ids[a:b], ids[b:]
    if not len(val_ids) or not len(test_ids):
        raise ValueError("Need at least five households for separate train, validation and test sets.")
    return (df[df.household_id.isin(train_ids)], df[df.household_id.isin(val_ids)],
            df[df.household_id.isin(test_ids)])


@st.cache_resource(show_spinner="Training household forecast models...")
def evaluate_models():
    data, source = load_training_data()
    train, valid, test = _split_households(data)
    candidates = {"Linear Regression": LinearRegression(),
                  "Random Forest": RandomForestRegressor(n_estimators=80, min_samples_leaf=2, random_state=42, n_jobs=1),
                  "Gradient Boosting": GradientBoostingRegressor(random_state=42)}
    val_scores, fitted = {}, {}
    for name, model in candidates.items():
        model.fit(train[FEATURES], train.target)
        val_scores[name] = mean_absolute_error(valid.target, model.predict(valid[FEATURES]))
        fitted[name] = model
    selected = min(val_scores, key=val_scores.get)
    model = candidates[selected]
    model.fit(pd.concat([train, valid])[FEATURES], pd.concat([train, valid]).target)
    pred = model.predict(test[FEATURES])
    naive = test.lag1.to_numpy()
    residuals = test.target.to_numpy() - pred
    metrics = {name: {"Validation MAE (kWh)": round(float(score), 2)} for name, score in val_scores.items()}
    metrics[selected].update({"Test MAE (kWh)": round(float(mean_absolute_error(test.target, pred)), 2),
                              "Test R²": round(float(r2_score(test.target, pred)), 3),
                              "Naive test MAE (kWh)": round(float(mean_absolute_error(test.target, naive)), 2)})
    return selected, model, metrics, source, float(np.quantile(np.abs(residuals), .8))


SIMPLE_RANGE = "Rough ±20% range"


REAL_FILE = Path(__file__).resolve().parents[1] / "data" / "real_household_bills.csv"


@st.cache_data(show_spinner=False)
def real_data_check():
    """Test the selected model on surveyed households it was not trained on."""
    if not REAL_FILE.exists():
        return None
    selected, model, _, source, _ = evaluate_models()
    if source == SYNTHETIC_SOURCE:  # surveyed households were never trained on: a clean hold-out
        raw = pd.read_csv(REAL_FILE)
        raw["kwh_30d"] = raw.kwh * 30 / raw.days
        rows = _rows_from_series(raw)
        if rows.empty:
            return None
        predicted = model.predict(rows[FEATURES])
        return {"households": int(raw.household_id.nunique()), "tested": int(rows.household_id.nunique()),
                "predictions": len(rows), "model_mae": float(mean_absolute_error(rows.target, predicted)),
                "naive_mae": float(mean_absolute_error(rows.target, rows.lag1)),
                "avg3_mae": float(mean_absolute_error(rows.target, rows.avg3)), "loho": False}
    # Surveyed rows are in the training table, so retrain without each household in turn.
    from sklearn.base import clone
    data, _ = load_training_data()
    survey_ids = [h for h in data.household_id.unique() if str(h).startswith(("Household", "Main"))]
    model_err, naive_err, avg3_err = [], [], []
    for household in survey_ids:
        test = data[data.household_id == household]
        fitted = clone(model).fit(data[data.household_id != household][FEATURES], data[data.household_id != household].target)
        model_err.extend(np.abs(test.target.to_numpy() - fitted.predict(test[FEATURES])))
        naive_err.extend(np.abs(test.target.to_numpy() - test.lag1.to_numpy()))
        avg3_err.extend(np.abs(test.target.to_numpy() - test.avg3.to_numpy()))
    return {"households": len(survey_ids), "tested": len(survey_ids), "predictions": len(model_err),
            "model_mae": float(np.mean(model_err)), "naive_mae": float(np.mean(naive_err)),
            "avg3_mae": float(np.mean(avg3_err)), "loho": True}


def session_forecast(history, appliance_est):
    """Return a shared forecast result used by the app pages."""
    clean = sorted(history, key=lambda x: (int(x.get("year", 0)), int(x["month"])))
    if not clean:
        value = float(appliance_est)
        return {"kwh": value, "low": value * .8, "high": value * 1.2,
                "method": "Appliance estimate", "range_label": SIMPLE_RANGE, "source": "Your household estimate", "metrics": {}}
    recent = clean[-3:]
    vals = [_scale_bill(x["kwh"], x.get("days", 30)) for x in recent]
    month = int(recent[-1]["month"]) % 12 + 1
    consecutive = len(recent) == 3 and all(
        (int(recent[i].get("year", 2026)) * 12 + int(recent[i]["month"])) + 1 ==
        (int(recent[i+1].get("year", 2026)) * 12 + int(recent[i+1]["month"])) for i in range(2))
    if len(recent) < 3 or not consecutive:
        center = vals[-1]
        return {"kwh": center, "low": center * .8, "high": center * 1.2,
                "method": "Naive last-month baseline", "range_label": SIMPLE_RANGE, "source": "Your latest bill, normalized to 30 days", "metrics": {}}
    selected, model, metrics, source, margin = evaluate_models()
    x = pd.DataFrame([_features(month, vals, appliance_est or np.mean(vals))], columns=FEATURES)
    estimate = max(0.0, float(model.predict(x)[0]))
    # Walk-forward test uses only earlier bills for each prediction.
    backtest = []
    ordered = sorted(clean, key=lambda h: (int(h.get("year", 2026)), int(h["month"])))
    for i in range(3, len(ordered)):
        window = ordered[i-3:i]
        dates = [int(h.get("year", 2026)) * 12 + int(h["month"]) for h in window]
        if dates[1] != dates[0] + 1 or dates[2] != dates[1] + 1:
            continue
        prior_values = [_scale_bill(h["kwh"], h.get("days", 30)) for h in window]
        target_month = int(ordered[i]["month"])
        vector = pd.DataFrame([_features(target_month, prior_values, appliance_est or np.mean(prior_values))], columns=FEATURES)
        ml_value = max(0.0, float(model.predict(vector)[0]))
        actual_value = _scale_bill(ordered[i]["kwh"], ordered[i].get("days", 30))
        backtest.append({"year": ordered[i].get("year", 2026), "month": target_month,
                         "actual": actual_value, "model": ml_value,
                         "naive": prior_values[-1]})
    return {"kwh": estimate, "low": max(0, estimate-margin), "high": estimate+margin,
            "method": selected, "range_label": "80% residual range", "source": source, "synthetic": is_synthetic(source),
            "metrics": metrics, "backtest": backtest, "margin": margin}


def predict_next(history, appliance_est):
    result = session_forecast(history, appliance_est)
    return result["kwh"], result["method"]


def get_model():
    name, model, metrics, _, _ = evaluate_models()
    return name, model, metrics