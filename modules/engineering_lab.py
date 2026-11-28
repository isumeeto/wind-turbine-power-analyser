"""Pure engineering formulas for the guided calculation laboratory."""
import math

BETZ_LIMIT = 16 / 27


def swept_area(radius_m: float) -> float:
    if radius_m <= 0: raise ValueError("Rotor radius must be greater than zero.")
    return math.pi * radius_m ** 2


def wind_power_kw(density: float, area: float, speed: float) -> float:
    if density <= 0 or area <= 0 or speed < 0: raise ValueError("Density and area must be positive; wind speed cannot be negative.")
    return .5 * density * area * speed ** 3 / 1000


def electrical_estimate_kw(wind_kw: float, cp: float, efficiency: float) -> float:
    if wind_kw < 0 or not 0 <= cp <= BETZ_LIMIT or not 0 < efficiency <= 1:
        raise ValueError("Use 0 ≤ Cp ≤ 16/27 and 0 < efficiency ≤ 1.")
    return wind_kw * cp * efficiency


def energy_kwh(power_kw: float, hours: float) -> float:
    if power_kw < 0 or hours < 0: raise ValueError("Power and duration cannot be negative.")
    return power_kw * hours


def capacity_factor_pct(energy: float, rated_kw: float, hours: float) -> float:
    if energy < 0 or rated_kw <= 0 or hours <= 0: raise ValueError("Energy cannot be negative; rated power and available time must be positive.")
    return energy / (rated_kw * hours) * 100
