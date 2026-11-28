"""Plotly figures used by the Streamlit interface."""
import plotly.express as px
import plotly.graph_objects as go

GREEN = "#45c486"


def power_scatter(data):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=data.wind_speed_ms, y=data.measured_power_kw, mode="markers", name="Measured", marker={"color": GREEN, "size": 7, "opacity": .75}, customdata=data[["timestamp", "expected_power_kw"]], hovertemplate="%{customdata[0]}<br>Wind %{x:.2f} m/s<br>Measured %{y:.1f} kW<br>Expected %{customdata[1]:.1f} kW<extra></extra>"))
    curve = data.sort_values("wind_speed_ms")
    fig.add_trace(go.Scatter(x=curve.wind_speed_ms, y=curve.expected_power_kw, mode="lines", name="Illustrative reference", line={"color": "#f3b64b", "width": 2}))
    fig.update_layout(title="Measured power and reference curve", xaxis_title="Wind speed (m/s)", yaxis_title="Power (kW)", template="plotly_dark", legend={"orientation":"h"})
    return fig


def time_series(data, column, title, unit):
    fig = px.line(data, x="timestamp", y=column, title=title, template="plotly_dark")
    fig.update_traces(line_color=GREEN)
    fig.update_layout(xaxis_title="Timestamp", yaxis_title=unit)
    return fig


def deviation_chart(data):
    fig = px.bar(data, x="timestamp", y="deviation_kw", color="severity", color_discrete_map={"Normal":"#82909d", "Warning":"#f3b64b", "Critical":"#ef6b67"}, title="Power deviation over time", template="plotly_dark")
    fig.update_layout(xaxis_title="Timestamp", yaxis_title="Expected − measured (kW)")
    return fig


def energy_chart(data):
    fig = go.Figure(go.Bar(x=["Measured", "Expected"], y=[data.measured_energy_kwh.sum(), data.expected_energy_kwh.sum()], marker_color=[GREEN, "#f3b64b"], hovertemplate="%{x}<br>%{y:.1f} kWh<extra></extra>"))
    fig.update_layout(title="Energy over selected period", yaxis_title="Energy (kWh)", template="plotly_dark")
    return fig
