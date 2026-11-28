"""Plain-text engineering report and CSV export helpers."""
from datetime import datetime


def generate_report(filename: str, data, summary: dict, config: dict, anomalies) -> str:
    period = f"{data.timestamp.min()} to {data.timestamp.max()}" if not data.empty else "No valid data"
    return f"""WINDWISE — Wind Turbine Power Performance Analyzer
Generated: {datetime.now().isoformat(timespec='seconds')}
Dataset: {filename}
Analysis period: {period}
Observations: {len(data)}

REFERENCE CURVE CONFIGURATION (illustrative, not manufacturer-certified)
Rated power: {config['rated_power_kw']:.2f} kW | Cut-in: {config['cut_in_ms']:.2f} m/s | Rated speed: {config['rated_speed_ms']:.2f} m/s | Cut-out: {config['cut_out_ms']:.2f} m/s
Air density: {config['air_density_kg_m3']:.3f} kg/m³ | Rotor area: {config['rotor_area_m2']:.1f} m²

PERFORMANCE
Average measured power: {summary['average_measured_power_kw']:.2f} kW
Average expected power: {summary['average_expected_power_kw']:.2f} kW
Measured energy: {summary['total_measured_energy_kwh']:.2f} kWh
Expected energy: {summary['total_expected_energy_kwh']:.2f} kWh
Average deviation (expected − measured): {summary['average_deviation_kw']:.2f} kW
Maximum deviation: {summary['maximum_deviation_kw']:.2f} kW
Minimum deviation: {summary['minimum_deviation_kw']:.2f} kW
Capacity factor: {summary['capacity_factor_pct']:.2f}%
Analyzed duration: {summary['duration_hours']:.2f} h
Anomalies: {len(anomalies)} (Warning: {(anomalies.severity == 'Warning').sum()}, Critical: {(anomalies.severity == 'Critical').sum()})

METHOD AND ASSUMPTIONS
Expected power uses a configurable cubic ramp from cut-in to rated speed, rated plateau until cut-out, and zero outside. It is illustrative, not a certified turbine curve. Expected − measured is positive for underperformance. Each reading's power is held until the next timestamp; the final reading contributes zero interval energy because no following timestamp is known. Capacity factor uses summed intervals and configured rated power. Available wind power, if calculated, is incident wind power through rotor swept area, not electrical output.

INTERPRETATION AND LIMITATIONS
Deviation flags identify differences from the selected reference only. They do not diagnose faults. Potential causes include downtime, curtailment, turbulence, air-density variation, operating restrictions, or measurement error. Results depend on input data quality and selected assumptions and are not a commercial turbine validation.
"""
