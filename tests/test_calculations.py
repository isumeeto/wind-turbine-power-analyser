import pandas as pd
import pytest

from modules.calculations import add_energy_intervals, available_wind_power_kw, performance_summary


def test_available_wind_power():
    assert available_wind_power_kw(10, 1.2, 50) == pytest.approx(30)


def test_energy_uses_irregular_intervals_and_last_is_zero():
    df = pd.DataFrame({"timestamp":pd.to_datetime(["2026-01-01 00:00", "2026-01-01 00:30", "2026-01-01 02:00"]),"measured_power_kw":[10,20,30],"expected_power_kw":[12,24,36]})
    result = add_energy_intervals(df)
    assert result.interval_hours.tolist() == pytest.approx([.5, 1.5, 0])
    assert result.measured_energy_kwh.sum() == pytest.approx(35)
    assert result.expected_energy_kwh.sum() == pytest.approx(42)


def test_capacity_factor_uses_valid_duration():
    df = add_energy_intervals(pd.DataFrame({"timestamp":pd.to_datetime(["2026-01-01 00:00", "2026-01-01 01:00"]),"measured_power_kw":[50,50],"expected_power_kw":[100,100],"deviation_kw":[50,50]}))
    assert performance_summary(df, 100)["capacity_factor_pct"] == pytest.approx(50)
