"""CSV loading and validation for WindWise."""
from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = ("timestamp", "wind_speed_ms", "measured_power_kw")


def validate_dataframe(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Return valid rows, blocking errors, and non-fatal warnings.

    Invalid measurement rows are excluded and counted in warnings; missing required
    columns block processing. Duplicate timestamps are reduced to the first row.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        return pd.DataFrame(columns=REQUIRED_COLUMNS), [f"Missing required column(s): {', '.join(missing)}"], []
    data = raw.loc[:, REQUIRED_COLUMNS].copy()
    initial = len(data)
    data["timestamp"] = pd.to_datetime(data["timestamp"], errors="coerce")
    for col in ("wind_speed_ms", "measured_power_kw"):
        data[col] = pd.to_numeric(data[col], errors="coerce")
    invalid = data[list(REQUIRED_COLUMNS)].isna().any(axis=1)
    invalid |= (data["wind_speed_ms"] < 0) | (data["measured_power_kw"] < 0)
    invalid_count = int(invalid.sum())
    data = data.loc[~invalid].copy()
    duplicate_count = int(data["timestamp"].duplicated(keep="first").sum())
    data = data.drop_duplicates("timestamp", keep="first").sort_values("timestamp").reset_index(drop=True)
    warnings = []
    if invalid_count:
        warnings.append(f"Excluded {invalid_count} invalid or incomplete row(s) out of {initial}.")
    if duplicate_count:
        warnings.append(f"Removed {duplicate_count} duplicate timestamp row(s); kept the first occurrence.")
    if data.empty:
        return data, ["No valid observations remain after validation."], warnings
    return data, [], warnings


def load_csv(source) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Read CSV input and validate it."""
    try:
        return validate_dataframe(pd.read_csv(source))
    except Exception as exc:
        return pd.DataFrame(columns=REQUIRED_COLUMNS), [f"Could not read CSV: {exc}"], []
