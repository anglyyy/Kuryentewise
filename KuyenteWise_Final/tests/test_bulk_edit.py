from utils.bulk_edit import apply_bulk, validate
from utils.estimator import build_table, total_kwh

APPS = [{"name": "Refrigerator", "watts": 200, "qty": 1, "hours": 24},
        {"name": "Ceiling fan", "watts": 75, "qty": 2, "hours": 8}]


def test_only_selected_rows_change():
    out = apply_bulk(APPS, [1], "hours", 5)
    assert out[0] == APPS[0] and out[1]["hours"] == 5 and APPS[1]["hours"] == 8
    assert apply_bulk(APPS, [0], "percent", 50)[0]["watts"] == 100
    assert apply_bulk(APPS, [0], "reset")[0]["watts"] == 150


def test_invalid_values_rejected():
    assert validate(APPS) == []
    bad = [{"name": " ", "watts": 0, "qty": 100, "hours": 25}]
    assert len(validate(bad)) == 4


def test_totals_match_estimator():
    out = apply_bulk(APPS, [0, 1], "qty", 3)
    assert round(build_table(out, 13)["kWh/month"].sum(), 2) == round(total_kwh(out), 2)
