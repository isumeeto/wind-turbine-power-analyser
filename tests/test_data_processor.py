import pandas as pd

from modules.data_processor import validate_dataframe


def test_missing_columns_block():
    _, errors, _ = validate_dataframe(pd.DataFrame({"timestamp": []}))
    assert "Missing required column" in errors[0]


def test_invalid_duplicate_and_sort():
    raw = pd.DataFrame({"timestamp":["2026-01-02","2026-01-01","2026-01-01","bad"],"wind_speed_ms":[4,3,9,-1],"measured_power_kw":[10,5,9,3]})
    data, errors, warnings = validate_dataframe(raw)
    assert not errors
    assert len(data) == 2
    assert data.timestamp.is_monotonic_increasing
    assert data.wind_speed_ms.tolist() == [3,4]
    assert any("invalid" in x for x in warnings)
    assert any("duplicate" in x for x in warnings)
