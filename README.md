# WindWise — Wind Turbine Power Performance Analyzer

## Interactive simulator update

The Overview now contains an educational turbine simulator with a front-elevation 2D SVG rotor schematic, input controls for wind speed, pitch, blade profile and generator resistance, calculated model instruments, record/clear/CSV export, live-record scatter plots, guided experiment procedures, and executed model verification cases. The blades rotate in the correct vertical rotor plane around a centered hub; animation period follows calculated RPM.

The simulator is implemented in `modules/simulation_engine.py`. It calculates swept area (including the hub exclusion), available wind power, deterministic profile-specific Cp versus TSR curves, a Thevenin DC-equivalent generator/load, and integrates `J dω/dt = T_aero − T_generator − Bω`. Cp is bounded by the Betz limit. The default simulator rotor is 0.5 m in diameter to represent a small laboratory-scale educational rotor; its three profile curves, profile optimum pitch/TSR, generator constants, inertia, damping, and integration startup perturbation are illustrative assumptions, not measured turbine specifications. The voltage/current model uses finite load resistance; 1 MΩ approximates open circuit.

START integrates the operating model to a deterministic steady operating point and the SVG rotor animation rotates at the calculated RPM. PAUSE/STOP freeze the scene, RESET clears the run and recorded data, and RECORD/CLEAR manage experimental readings. The simulator is an educational model, not a digital twin or safety controller.

WindWise is a local, software-only academic prototype for examining how measured electrical power compares with an illustrative turbine reference curve at different wind speeds. It demonstrates data validation, energy integration over timestamp intervals, performance summaries, and transparent deviation flags. The bundled readings are **simulated** and must not be described as field measurements.

## Problem and objectives

Wind turbines can produce less or more power than a reference expectation because of operating conditions, downtime, curtailment, environmental variation, or data quality. WindWise lets students load a time series, compare measured power with an explicitly configurable model, estimate energy, and inspect deviations. It is an educational analysis aid, not a commercial monitoring or fault-diagnosis system.

## Technology

- Python and Streamlit for local application and navigation
- Pandas and NumPy for validation and calculations
- Plotly for interactive graphs
- Pytest for engineering and data-processing checks

## Architecture and files

```text
windwise/
├── app.py                         # Streamlit UI, controls, filtering, exports
├── requirements.txt
├── README.md
├── data/sample_wind_data.csv       # Simulated demonstration observations
├── modules/
│   ├── data_processor.py          # CSV loading, validation, sorting, warnings
│   ├── power_curve.py             # Configurable illustrative reference curve
│   ├── calculations.py            # Wind power, interval energy, summary, CF
│   ├── engineering_lab.py         # Guided calculation lab formula functions
│   ├── simulation_engine.py       # Rotor dynamic model and DC generator model
│   ├── anomaly_detector.py         # Explainable deviation rule and severity
│   ├── visualizations.py           # Plotly figure builders
│   └── report_generator.py         # Downloadable engineering report text
└── tests/                          # Pytest coverage of formulas, simulation, validation
```

## Engineering methods and assumptions

### Available wind power

`P_wind = 0.5 × ρ × A × v³`, where `ρ` is air density in kg/m³, `A` is rotor swept area in m², and `v` is wind speed in m/s. WindWise converts watts to kW. This is incident kinetic power in the airflow through the swept area, not electrical turbine output. The app displays this estimate in processed readings but does not treat it as expected electrical power.

### Illustrative reference curve

For cut-in speed `v_ci`, rated speed `v_r`, rated power `P_r`, and cut-out speed `v_co`, the prototype uses a cubic ramp `P_r × ((v − v_ci)/(v_r − v_ci))³` from cut-in to rated speed, a rated-power plateau from rated speed up to cut-out, and zero below cut-in or at/above cut-out. This is an intentionally simple, configurable teaching curve. It is **not a manufacturer's certified curve** and does not represent a named turbine.

### Deviation, energy, and capacity factor

- Deviation is `expected electrical power − measured electrical power` in kW. Positive means measured power is below the selected reference.
- Each observation's power is held constant until the next timestamp. Energy is the sum of `power × interval_hours`; irregular intervals are honored. The final reading contributes zero because its following duration is unknown. Duplicate timestamps are removed before analysis.
- Capacity factor is `measured energy / (configured rated power × summed valid interval duration) × 100`. It is shown as unavailable if the valid duration is zero. It depends on the selected period, data cadence, and configured rated power.
- Anomaly flags compute positive deviation as a share of expected power and apply a configurable threshold only within the modeled operating region where expected power is positive. Warning begins above the threshold; Critical begins above twice the threshold. These flags do not prove a mechanical fault.

Potential explanations include downtime, curtailment, turbulence, air-density variation, operating restrictions, and sensor or measurement error. The model does not diagnose which cause applies.

## Installation and run

Requires Python 3.10 or newer. From the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

The application runs locally and needs no paid API, hardware, or cloud account. After dependencies are installed, normal app use does not require internet access.

## Dataset format and upload

CSV must contain these exact columns:

```csv
timestamp,wind_speed_ms,measured_power_kw
2026-01-01 10:00:00,3.5,12
2026-01-01 11:00:00,5.0,35
```

In the sidebar choose **Upload Dataset**, select a CSV, and click **Validate and load dataset**. The app reports missing columns, unreadable files, and invalid rows. Non-numeric/missing measurements, unparseable timestamps, and negative wind speed or power are excluded with counts. Duplicate timestamps keep the first row with a warning. Remaining readings are sorted chronologically. A sample CSV download is available on that page.

## Analysis and exports

Dashboard charts show the measured/reference power curve, measured power over time, deviations, and energy. Date filtering updates dashboard metrics and figures. Performance Analysis provides detailed processed values. Anomaly Detection lets users filter warning and critical flags. Reports offers a text engineering report, processed-reading CSV, and anomaly CSV.

## Testing

Run from the project directory:

```powershell
python -m pytest -q
```

Tests cover available wind power, irregular-interval energy, capacity factor, reference curve behavior, data validation, and anomaly thresholds.
Additional tests cover swept area, the Betz-bounded profile curves, pitch/profile response, generator loading, and cut-in/cut-out behavior.

## Screenshots

Screenshots can be added here after launching the app, for example `![WindWise dashboard](docs/dashboard.png)`.

## Limitations and future scope

The curve is simplified and not manufacturer data. The constant-power hold between observations can misestimate energy if the turbine changes output within an interval; the last interval is excluded. This first version has no timezone-specific handling, database, state history across restarts, air-density compensation in the electrical reference curve, or PDF report. Future work could add documented manufacturer curves with licensing, richer missing-data diagnostics, uncertainty bounds, power-curve binning, CSV report metadata, and cross-period comparisons. No generated result should be presented as an actual turbine measurement.
