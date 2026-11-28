import math
import pytest
from modules.engineering_lab import BETZ_LIMIT, capacity_factor_pct, electrical_estimate_kw, energy_kwh, swept_area, wind_power_kw

def test_swept_area_known_value(): assert swept_area(2) == pytest.approx(math.pi * 4)
def test_available_wind_power_known_value(): assert wind_power_kw(1.2, 10, 10) == pytest.approx(6)
def test_betz_and_electrical_estimate():
    assert BETZ_LIMIT == pytest.approx(.5925925926)
    assert electrical_estimate_kw(100, .4, .9) == pytest.approx(36)
def test_energy_and_capacity_factor():
    assert energy_kwh(20, 3) == 60
    assert capacity_factor_pct(60, 40, 3) == 50
