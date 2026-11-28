import pytest

from modules.power_curve import reference_power


def test_piecewise_curve_and_bounds():
    vals = reference_power([2, 3, 7.5, 12, 24.9, 25], 500, 3, 12, 25)
    assert vals[0] == 0
    assert vals[1] == 0
    assert vals[2] == pytest.approx(62.5)
    assert vals[3] == 500
    assert vals[4] == 500
    assert vals[5] == 0


def test_invalid_curve_rejected():
    with pytest.raises(ValueError):
        reference_power([5], 500, 12, 3, 25)
