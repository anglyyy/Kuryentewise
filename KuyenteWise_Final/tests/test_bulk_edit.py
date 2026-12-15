from utils.bulk_edit import bulk_update, validate_appliances


def test_percent_changes_only_selected_rows():
    apps = [{"name": "Fan", "watts": 60, "qty": 1, "hours": 8}, {"name": "Iron", "watts": 1000, "qty": 1, "hours": 1}]
    out = bulk_update(apps, [0], "watts_percent", 50)
    assert out[0]["watts"] == 30 and out[1] == apps[1]
    assert not validate_appliances(out)[1]
