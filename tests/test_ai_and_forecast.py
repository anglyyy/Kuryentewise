import pandas as pd
from models.predictor import _features, _rows_from_series, _scale_bill
from utils.ai_engine import recommendations, detect_anomalies, answer, dashboard_insights


def test_bill_kwh_scales_to_30_days():
    assert _scale_bill(200, 30) == 200
    assert round(_scale_bill(200, 29), 2) == 206.9


def test_forecast_features_use_three_recent_months():
    values = _features(4, [100, 120, 150], 130)
    assert values[2:5] == [150, 120, 100]
    assert values[5] == 123.33333333333333
    assert values[6] == -50


def test_training_rows_skip_nonconsecutive_months():
    data = pd.DataFrame([
        {"household_id":"a","year":2026,"month":m,"kwh_30d":100+m}
        for m in (1,2,3,4,6)
    ])
    rows = _rows_from_series(data)
    assert len(rows) == 1
    assert rows.iloc[0].target == 104


def test_savings_are_ranked_by_peso_value():
    apps=[{"name":"Aircon","watts":900,"qty":1,"hours":4},
          {"name":"LED light bulb","watts":10,"qty":4,"hours":8}]
    tips=recommendations(apps,13)
    assert tips[0]["saved_php"] >= tips[1]["saved_php"]
    assert tips[0]["saved_kwh"] > 0


def test_classifier_routes_supported_and_offtopic_questions():
    apps=[{"name":"Refrigerator","watts":150,"qty":1,"hours":24}]
    fc={"kwh":200,"low":170,"high":230}
    assert "Refrigerator" in answer("pila konsumo ref",apps,[],13,fc)
    assert "cannot" not in answer("what is the weather",apps,[],13,fc).lower()
    assert "electricity use" in answer("what is the weather",apps,[],13,fc).lower()


def test_anomaly_and_dashboard_insights_use_history():
    history=[{"year":2026,"month":m,"days":30,"kwh":200,"bill":2600} for m in (1,2,3)]
    history[-1]["kwh"]=350
    assert detect_anomalies(history,[],13)
    assert dashboard_insights(history)
