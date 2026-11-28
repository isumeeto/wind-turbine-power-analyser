"""Deterministic educational wind turbine and DC-equivalent generator model.

Model constants and blade curves are illustrative assumptions, not commercial data.
"""
from __future__ import annotations
import math
from functools import lru_cache

BETZ_LIMIT = 16 / 27
PROFILES = {
    "Straight": {"lambda_opt": 2.5, "cp_peak": .28, "pitch_opt":55.0},
    "40°": {"lambda_opt": 3.8, "cp_peak": .38, "pitch_opt":40.0},
    "Aero": {"lambda_opt": 5.8, "cp_peak": .46, "pitch_opt":30.0},
}
KE = KT = .015  # SI-compatible DC-equivalent constants for the illustrative 0.5 m rotor
R_INTERNAL = .5
INERTIA = .03
DAMPING = .0005


@lru_cache(maxsize=256)
def swept_area_m2(diameter_m: float, hub_diameter_m: float = 0) -> float:
    if diameter_m <= 0 or hub_diameter_m < 0 or hub_diameter_m >= diameter_m:
        raise ValueError("Require diameter > 0 and 0 ≤ hub diameter < rotor diameter.")
    return math.pi * (diameter_m**2 - hub_diameter_m**2) / 4


@lru_cache(maxsize=8192)
def cp_from_tsr(tsr: float, profile: str, pitch_deg: float = 0) -> float:
    """Smooth illustrative Cp curve, shifted by pitch and bounded by Betz."""
    if profile not in PROFILES: raise ValueError("Unknown blade profile.")
    if tsr <= 0: return 0.0
    p = PROFILES[profile]
    optimum = p["lambda_opt"]
    pitch_factor = math.exp(-((pitch_deg-p["pitch_opt"])/24)**2)
    peak = p["cp_peak"] * pitch_factor
    cp = peak * (tsr / optimum) * math.exp(1 - tsr / optimum)
    return min(BETZ_LIMIT, max(0.0, cp))


@lru_cache(maxsize=4096)
def generator_readings(omega_rad_s: float, load_ohm: float):
    """Thevenin DC equivalent; high finite resistance approximates open circuit."""
    if load_ohm <= 0: raise ValueError("Load resistance must be greater than zero.")
    emf = KE * max(0.0, omega_rad_s)
    current = emf / (R_INTERNAL + load_ohm)
    voltage = current * load_ohm
    power = voltage * current
    return {"emf_v":emf,"voltage_v":voltage,"current_a":current,"electrical_power_w":power,"generator_torque_nm":KT*current}


@lru_cache(maxsize=2048)
def simulate_operating_point(wind_speed_ms: float, pitch_deg: float, profile: str,
                             load_ohm: float, diameter_m: float = .5,
                             hub_diameter_m: float = .04, density_kg_m3: float = 1.225,
                             rated_power_kw: float = .02, cut_in_ms: float = 3.0,
                             rated_speed_ms: float = 12.0, cut_out_ms: float = 25.0,
                             duration_s: float = 90.0, dt_s: float = .05):
    """Integrate J*dω/dt = T_aero - T_gen - Bω to a reproducible operating point."""
    if wind_speed_ms < 0 or density_kg_m3 <= 0 or not 0 <= pitch_deg <= 90:
        raise ValueError("Wind speed must be nonnegative, density positive, and pitch 0–90 degrees.")
    if not (0 <= cut_in_ms < rated_speed_ms < cut_out_ms): raise ValueError("Require cut-in < rated speed < cut-out.")
    if rated_power_kw <= 0 or dt_s <= 0 or duration_s < 0: raise ValueError("Invalid rated power or integration interval.")
    area=swept_area_m2(diameter_m,hub_diameter_m)
    p_wind=.5*density_kg_m3*area*wind_speed_ms**3
    omega=.25  # Small deterministic startup perturbation lets the rotor accelerate from rest.
    operating=cut_in_ms <= wind_speed_ms < cut_out_ms and wind_speed_ms > 0
    if operating:
        for _ in range(math.ceil(duration_s/dt_s)):
            tsr=omega*(diameter_m/2)/wind_speed_ms
            cp=cp_from_tsr(tsr,profile,pitch_deg)
            p_aero=cp*p_wind
            t_aero=p_aero/max(omega,.25)
            gen=generator_readings(omega,load_ohm)
            acceleration=(t_aero-gen["generator_torque_nm"]-DAMPING*omega)/INERTIA
            omega=max(0.0,omega+acceleration*dt_s)
    if not operating or duration_s <= 0:
        omega = 0.0
    gen=generator_readings(omega,load_ohm)
    tsr=omega*(diameter_m/2)/wind_speed_ms if wind_speed_ms>0 else 0.0
    cp=cp_from_tsr(tsr,profile,pitch_deg) if operating else 0.0
    p_aero=cp*p_wind if operating else 0.0
    electrical=min(gen["electrical_power_w"],rated_power_kw*1000) if operating else 0.0
    if not operating: omega=0.0; tsr=0.0; cp=0.0; p_aero=0.0
    return {"wind_speed_ms":wind_speed_ms,"rpm":omega*60/(2*math.pi),"omega_rad_s":omega,
            "tsr":tsr,"cp":cp,"available_wind_power_w":p_wind,"aero_power_w":p_aero,
            "electrical_power_w":electrical,"voltage_v":gen["voltage_v"],"current_a":gen["current_a"],
            "load_ohm":load_ohm,"electrical_efficiency": electrical/p_aero if p_aero>0 else 0.0,
            "overall_coefficient":electrical/p_wind if p_wind>0 else 0.0,"operating":operating,
            "profile":profile,"pitch_deg":pitch_deg,"area_m2":area}
