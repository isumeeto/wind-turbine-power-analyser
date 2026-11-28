"""Configurable illustrative turbine reference power curve."""
from __future__ import annotations

import numpy as np


def reference_power(wind_speed_ms, rated_power_kw: float = 500.0,
                    cut_in_ms: float = 3.0, rated_speed_ms: float = 12.0,
                    cut_out_ms: float = 25.0):
    """Piecewise illustrative curve: cubic rise to rated, then rated to cut-out."""
    if rated_power_kw <= 0 or not (0 <= cut_in_ms < rated_speed_ms < cut_out_ms):
        raise ValueError("Require rated power > 0 and 0 <= cut-in < rated speed < cut-out.")
    speeds = np.asarray(wind_speed_ms, dtype=float)
    span = rated_speed_ms - cut_in_ms
    fraction = np.clip((speeds - cut_in_ms) / span, 0.0, 1.0)
    power = rated_power_kw * fraction ** 3
    power = np.where((speeds < cut_in_ms) | (speeds >= cut_out_ms), 0.0, power)
    return float(power) if power.ndim == 0 else power
