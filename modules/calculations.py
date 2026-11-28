"""Wind power, time-weighted energy, and performance calculations."""
from __future__ import annotations

import numpy as np
import pandas as pd


def available_wind_power_kw(wind_speed_ms, air_density_kg_m3: float, rotor_area_m2: float):
    """Power in undisturbed wind through swept area; not turbine electrical output."""
    if air_density_kg_m3 <= 0 or rotor_area_m2 <= 0:
        raise ValueError("Air density and rotor area must be positive.")
    result = 0.5 * air_density_kg_m3 * rotor_area_m2 * np.asarray(wind_speed_ms, dtype=float) ** 3 / 1000
    return float(result) if np.ndim(result) == 0 else result


def add_energy_intervals(data: pd.DataFrame) -> pd.DataFrame:
    """Assign each reading the interval until its next timestamp; final interval is 0.

    This forward-hold assumption avoids inventing a duration after the final reading.
    """
    out = data.sort_values("timestamp").copy().reset_index(drop=True)
    ts = pd.to_datetime(out["timestamp"])
    hours = ts.shift(-1).sub(ts).dt.total_seconds().div(3600)
    out["interval_hours"] = hours.fillna(0).clip(lower=0)
    out["measured_energy_kwh"] = out["measured_power_kw"] * out["interval_hours"]
    out["expected_energy_kwh"] = out["expected_power_kw"] * out["interval_hours"]
    return out


def performance_summary(data: pd.DataFrame, rated_power_kw: float) -> dict:
    if data.empty:
        return {k: float("nan") for k in ("average_measured_power_kw", "average_expected_power_kw", "total_measured_energy_kwh", "total_expected_energy_kwh", "average_deviation_kw", "maximum_deviation_kw", "minimum_deviation_kw", "capacity_factor_pct", "duration_hours")}
    duration = float(data["interval_hours"].sum())
    actual_energy = float(data["measured_energy_kwh"].sum())
    expected_energy = float(data["expected_energy_kwh"].sum())
    cf = actual_energy / (rated_power_kw * duration) * 100 if rated_power_kw > 0 and duration > 0 else float("nan")
    dev = data["deviation_kw"]
    return {
        "average_measured_power_kw": float(data["measured_power_kw"].mean()),
        "average_expected_power_kw": float(data["expected_power_kw"].mean()),
        "total_measured_energy_kwh": actual_energy,
        "total_expected_energy_kwh": expected_energy,
        "average_deviation_kw": float(dev.mean()),
        "maximum_deviation_kw": float(dev.max()),
        "minimum_deviation_kw": float(dev.min()),
        "capacity_factor_pct": cf,
        "duration_hours": duration,
    }
