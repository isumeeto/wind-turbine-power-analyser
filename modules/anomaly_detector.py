"""Transparent power-curve deviation flags."""
import pandas as pd


def detect_anomalies(data: pd.DataFrame, threshold_pct: float = 25.0,
                     cut_in_ms: float = 3.0, cut_out_ms: float = 25.0) -> pd.DataFrame:
    """Flag underperformance only in the operating region, relative to expected power."""
    out = data.copy()
    in_region = out["wind_speed_ms"].ge(cut_in_ms) & out["wind_speed_ms"].lt(cut_out_ms) & out["expected_power_kw"].gt(0)
    out["deviation_pct"] = float("nan")
    out.loc[in_region, "deviation_pct"] = out.loc[in_region, "deviation_kw"] / out.loc[in_region, "expected_power_kw"] * 100
    out["severity"] = "Normal"
    warn = in_region & out["deviation_pct"].gt(threshold_pct)
    critical = in_region & out["deviation_pct"].gt(threshold_pct * 2)
    out.loc[warn, "severity"] = "Warning"
    out.loc[critical, "severity"] = "Critical"
    out["explanation"] = "Measured power is within the configured deviation threshold."
    out.loc[warn, "explanation"] = "Measured power is below the reference curve beyond the configured threshold."
    out.loc[critical, "explanation"] = "Measured power is substantially below the reference curve; investigate operating context."
    out.loc[~in_region, "explanation"] = "Outside the modeled operating region; excluded from underperformance alerts."
    return out
