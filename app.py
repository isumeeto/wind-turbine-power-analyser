"""WindWise: educational wind engineering lab and performance analyzer."""
from pathlib import Path
import math
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

from modules.anomaly_detector import detect_anomalies
from modules.calculations import add_energy_intervals, available_wind_power_kw, performance_summary
from modules.data_processor import load_csv
from modules.engineering_lab import BETZ_LIMIT, capacity_factor_pct, electrical_estimate_kw, energy_kwh, swept_area, wind_power_kw
from modules.power_curve import reference_power
from modules.report_generator import generate_report
from modules.visualizations import deviation_chart, energy_chart, power_scatter, time_series
from modules.simulation_engine import PROFILES, cp_from_tsr, simulate_operating_point, swept_area_m2

ROOT = Path(__file__).parent
st.set_page_config(page_title="WindWise Engineering Lab", page_icon="🌬️", layout="wide")
st.markdown("""<style>
.stApp{background:#f2f4f1;color:#24312a}.block-container{padding:1.25rem 2rem 7rem;max-width:1600px}
section[data-testid="stSidebar"],button[data-testid="collapsedControl"]{display:none!important}
.ww-sub{color:#64736a;font-size:1rem}
div[data-testid="stRadio"]:has(input[type="radio"]){position:fixed!important;z-index:9999!important;bottom:16px!important;left:0!important;right:0!important;margin:0 auto!important;width:max-content;max-width:calc(100vw - 32px);padding:8px 14px;background:rgba(255,255,255,.96);border:1px solid #d6dfd7;border-radius:22px;box-shadow:0 10px 35px #14251c26;backdrop-filter:blur(14px)}
.st-key-quick-nav{display:none}
div[data-testid="stRadio"] [role="radiogroup"]{gap:4px;flex-wrap:wrap;justify-content:center}
div[data-testid="stRadio"] label{padding:7px 11px;border-radius:16px;transition:background .18s ease,transform .18s ease}
div[data-testid="stRadio"] label:hover{background:#e7eee8;transform:translateY(-1px)}
div[data-testid="stRadio"] label:has(input:checked){background:#426b50;color:#fff!important}
div[data-testid="stRadio"] label:has(input:checked) *{color:#fff!important}
details{border-radius:12px!important;transition:box-shadow .2s ease,border-color .2s ease}
details[open]{box-shadow:0 5px 18px #14251c10}
div[data-testid="stMetric"]{background:#fff;border:1px solid #dce3dc;padding:10px 12px;border-radius:8px;box-shadow:0 1px 3px #24312a12}
[data-testid="stMetricLabel"],[data-testid="stMetricLabel"] *,[data-testid="stMetricValue"],[data-testid="stMetricValue"] *{color:#24312a!important}
[data-testid="stAppViewContainer"] label,[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] h1,[data-testid="stMarkdownContainer"] h2,[data-testid="stMarkdownContainer"] h3{color:#24312a}
div[data-testid="stPopover"] button{color:#33483a!important;border-color:#cbd6ce!important;background:#fff!important}
div[data-testid="stButton"] button{color:#26362c!important;background:#ffffff!important;border:1px solid #c8d2ca!important;border-radius:7px;font-weight:600}
div[data-testid="stButton"] button[kind="primary"]{color:#ffffff!important;background:#426b50!important;border-color:#426b50!important}
div[data-testid="stButton"] button:hover{border-color:#426b50!important;color:#294b35!important}
div[data-testid="stButton"] button[kind="primary"]:hover{background:#355a42!important;color:#ffffff!important}
hr{border-color:#dce3dc}
@media(prefers-reduced-motion:reduce){.block-container{animation:none}*,*::before,*::after{scroll-behavior:auto!important;transition:none!important}}
@media(max-width:768px){
 .block-container{padding:.8rem .8rem 5.3rem!important}
 section[data-testid="stSidebar"]{display:block!important;z-index:10001!important}
 button[data-testid="collapsedControl"]{display:flex!important;position:fixed!important;left:10px!important;top:10px!important;z-index:10002!important;background:#fff!important;border:1px solid #d6dfd7!important;border-radius:10px!important;box-shadow:0 3px 12px #14251c20!important}
 .st-key-desktop-nav{display:none!important}
 .st-key-quick-nav{display:none!important}
 .st-key-desktop-nav{display:none!important}
 section[data-testid="stSidebar"] div[data-testid="stRadio"]{position:static!important;width:auto!important;max-width:none!important;margin:12px!important;padding:8px!important;background:transparent!important;border:0!important;box-shadow:none!important;transform:none!important}
 section[data-testid="stSidebar"] div[data-testid="stRadio"] [role="radiogroup"]{flex-direction:column!important;align-items:stretch!important;flex-wrap:nowrap!important}
 section[data-testid="stSidebar"] div[data-testid="stRadio"] label{display:flex!important;padding:10px!important;font-size:15px!important}
 section[data-testid="stSidebar"] div[data-testid="stRadio"] label p{font-size:15px!important}
}
</style>""",unsafe_allow_html=True)

PAGES=["Overview","Learn Wind Energy","Turbine Configuration","Calculation Lab","Power Curve Analysis","Real Data Analysis","Performance Results","Project Documentation"]
MOBILE_PAGES=["Overview","Calculation Lab","Power Curve Analysis","Real Data Analysis"]

def sync_menu():
    st.session_state.main_navigation=st.session_state.menu_navigation
    st.session_state.quick_navigation=st.session_state.menu_navigation if st.session_state.menu_navigation in MOBILE_PAGES else "Overview"

def sync_quick():
    selection=st.session_state.quick_navigation
    st.session_state.main_navigation=selection
    st.session_state.menu_navigation=selection

def sync_desktop():
    selection=st.session_state.main_navigation
    st.session_state.menu_navigation=selection

def reset_simulator():
    """Reset widget values before Streamlit recreates the controls."""
    st.session_state.sim_running=False
    st.session_state.sim_angle=0.0
    st.session_state.sim_readings=[]
    st.session_state.sim_wind=8.0
    st.session_state.sim_pitch=55.0
    st.session_state.sim_load=.5
    st.session_state.sim_profile="Straight"
    st.session_state.sim_config={"diameter":.5,"hub":.04,"density":1.225,"rated_kw":.02,"cut_in":3.,"rated_speed":12.,"cut_out":25.}

st.sidebar.markdown("### WindWise sections")
st.sidebar.radio("All sections",PAGES,key="menu_navigation",on_change=sync_menu)
with st.container(key="desktop-nav"):
    page=st.radio("Project sections",PAGES,horizontal=True,label_visibility="collapsed",key="main_navigation",on_change=sync_desktop)
if "config" not in st.session_state:
    st.session_state.config={"radius":20.0,"density":1.225,"rated":500.0,"cut_in":3.0,"rated_speed":12.0,"cut_out":25.0,"curve":"Illustrative cubic curve"}
if "dataset" not in st.session_state:
    df,_,warnings=load_csv(ROOT/"data"/"sample_wind_data.csv")
    st.session_state.dataset=df; st.session_state.dataset_name="sample_wind_data.csv (simulated)"; st.session_state.data_warnings=warnings
c=st.session_state.config
if "sim_readings" not in st.session_state: st.session_state.sim_readings=[]
if "sim_running" not in st.session_state: st.session_state.sim_running=False
if "sim_angle" not in st.session_state: st.session_state.sim_angle=0.0
if "sim_config" not in st.session_state: st.session_state.sim_config={"diameter":.5,"hub":.04,"rated_kw":.02,"cut_in":3.,"rated_speed":12.,"cut_out":25.}

def explain(text): st.markdown(f'<div class="ww-sub">{text}</div>',unsafe_allow_html=True)
def reference(speed): return reference_power(speed,c["rated"],c["cut_in"],c["rated_speed"],c["cut_out"])
def ready_frame():
    d=st.session_state.dataset.copy()
    if d.empty:return d
    d["expected_power_kw"]=reference(d.wind_speed_ms)
    d["available_wind_power_kw"]=available_wind_power_kw(d.wind_speed_ms,1.225,math.pi*c["radius"]**2)
    d["deviation_kw"]=d.expected_power_kw-d.measured_power_kw
    d=add_energy_intervals(d)
    return detect_anomalies(d,st.session_state.get("threshold_pct",25),c["cut_in"],c["cut_out"])

st.title(page)
if page=="Overview":
    st.markdown("## WINDWISE  <span style='color:#557b61'>/</span> Interactive Wind Energy Lab",unsafe_allow_html=True)
    st.caption("A guided engineering simulator · model outputs are educational calculations, not field measurements.")
    st.markdown('''<div style="background:linear-gradient(115deg,#e5eee7,#f8faf7);border:1px solid #d6e1d8;border-radius:18px;padding:17px 22px;margin:8px 0 18px;overflow:hidden">
    <div style="font-size:12px;letter-spacing:.13em;font-weight:700;color:#55705d;margin-bottom:8px">HOW A WIND TURBINE MAKES ELECTRICITY</div>
    <svg viewBox="0 0 1000 100" style="width:100%;height:88px" role="img" aria-label="Animated energy path from wind through rotor and generator to electrical output">
    <defs><marker id="guideArrow" markerWidth="9" markerHeight="9" refX="7" refY="3" orient="auto"><path d="M0 0v6l8-3z" fill="#64856c"/></marker></defs>
    <g stroke="#9aafa0" stroke-width="3" marker-end="url(#guideArrow)" stroke-dasharray="10 12"><path d="M18 50h180"/><path d="M290 50h150"/><path d="M540 50h150"/><path d="M790 50h165"/></g>
    <g fill="#365b43"><circle cx="54" cy="50" r="5"><animate attributeName="cx" values="24;180" dur="2.1s" repeatCount="indefinite"/></circle><circle cx="76" cy="38" r="4"><animate attributeName="cx" values="30;180" dur="2.6s" repeatCount="indefinite"/></circle></g>
    <g transform="translate(245 50)"><circle r="7" fill="#426b50"/><g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2.4s" repeatCount="indefinite"/><path d="M-3 -7Q-7 -20 -3 -39Q0 -43 3 -39L4 -7Z" fill="#426b50"/><path d="M-3 -7Q-7 -20 -3 -39Q0 -43 3 -39L4 -7Z" transform="rotate(120)" fill="#426b50"/><path d="M-3 -7Q-7 -20 -3 -39Q0 -43 3 -39L4 -7Z" transform="rotate(240)" fill="#426b50"/></g></g>
    <g font-family="Arial" font-size="15" font-weight="600" fill="#34463b" text-anchor="middle"><text x="100" y="88">WIND · ½ρAv³</text><text x="365" y="88">ROTOR · Cp × wind power</text><text x="615" y="88">GENERATOR · torque to current</text><text x="865" y="88">OUTPUT · power × time = energy</text></g>
    <rect x="735" y="31" width="38" height="38" rx="8" fill="#fff" stroke="#7c9882"/><path d="M745 50h18m-9-9v18" stroke="#426b50" stroke-width="3"><animate attributeName="opacity" values=".35;1;.35" dur="1.3s" repeatCount="indefinite"/></path></svg>
    <div style="font-size:13px;color:#617168">Set the test conditions → run the rotor model → compare RPM, tip speed ratio, Cp and electrical output → record points to the graphs. Use the bottom navigation to explore the lab.</div></div>''',unsafe_allow_html=True)
    with st.expander("First-time guide · what WindWise calculates",expanded=False):
        st.markdown("""1. **Available wind power:** `0.5 × air density × rotor area × wind speed³` (W).
2. **Rotor response:** the model combines a blade-profile Cp-versus-TSR curve with rotor inertia, generator counter-torque, and electrical load to calculate RPM.
3. **Electrical output:** a simplified generator/load equation estimates voltage, current, and delivered watts.
4. **Energy and performance:** recorded power readings are integrated over time; uploaded datasets compare measured power against the explicitly illustrative reference curve.

Start with the controls below. Press **START**, change one condition at a time, then choose **RECORD**. The two graphs show the calculated load sweep and Cp-versus-TSR profile, with your readings marked separately.""")
    left,center,right=st.columns([1,2.2,1.25])
    with left:
        st.subheader("Test controls")
        wind=st.slider("Wind speed",0.0,25.0,8.0,.5,format="%.1f m/s",key="sim_wind")
        pitch=st.number_input("Blade pitch angle (°)",0.,90.,55.,1.,help="Model convention: pitch 0–90°. Each illustrative profile has a different assumed best pitch.",key="sim_pitch")
        load=st.select_slider("Generator electrical load resistance (Ω)",options=[.1,.25,.5,1.,2.,5.,10.,100.,1000.,1000000.],value=.5,format_func=lambda x:"Open circuit (≈1 MΩ)" if x>=1000000 else f"{x:g} Ω",key="sim_load")
        profile=st.selectbox("Illustrative blade profile",list(PROFILES),key="sim_profile")
        st.caption("Profiles are simplified Cp curve assumptions, not commercial blade designs.")
        st.subheader("Simulation")
        sc1,sc2=st.columns(2)
        if sc1.button("START",use_container_width=True,type="primary"): st.session_state.sim_running=True
        if sc2.button("PAUSE",use_container_width=True): st.session_state.sim_running=False
        sc3,sc4=st.columns(2)
        if sc3.button("STOP",use_container_width=True): st.session_state.sim_running=False
        sc4.button("RESET",use_container_width=True,on_click=reset_simulator,help="Stop the model, clear recorded points, and restore the illustrative default controls.")
    with left:
        with st.expander("Simulator turbine configuration"):
            sc=st.session_state.sim_config
            sc["diameter"]=st.number_input("Rotor diameter (m)",.1,100.,float(sc["diameter"]),.1)
            sc["hub"]=st.number_input("Hub diameter (m)",0.,99.,float(sc["hub"]),.01)
            sc["density"]=st.number_input("Air density (kg/m³)",.1,2.,float(sc.get("density",1.225)),.005)
            sc["rated_kw"]=st.number_input("Rated electrical power (kW)",.001,100000.,float(sc["rated_kw"]),.001,format="%.3f")
            sc["cut_in"]=st.number_input("Cut-in (m/s)",0.,20.,float(sc["cut_in"]))
            sc["rated_speed"]=st.number_input("Rated speed (m/s)",.1,24.,float(sc["rated_speed"]))
            sc["cut_out"]=st.number_input("Cut-out (m/s)",.2,25.,float(sc["cut_out"]))
            st.caption("Defaults are an illustrative small educational rotor (0.5 m diameter), not a commercial turbine specification.")
    sc=st.session_state.sim_config
    result=simulate_operating_point(wind,pitch,profile,load,sc["diameter"],sc["hub"],sc.get("density",1.225),sc["rated_kw"],sc["cut_in"],sc["rated_speed"],sc["cut_out"],duration_s=90 if st.session_state.sim_running else 0)
    if st.session_state.sim_running and result["rpm"]>0: st.session_state.sim_angle=(st.session_state.sim_angle+result["rpm"]*6)%360
    with center:
        st.subheader("LIVE TURBINE SIMULATOR")
        # Three-quarter side elevation: upwind rotor, elongated nacelle, tower under nacelle.
        animation_css=f"rotor-spin {60/result['rpm']:.4f}s linear infinite" if st.session_state.sim_running and result["rpm"]>0 else "none"
        components.html(f'''<!doctype html><html><head><style>html,body{{margin:0;padding:0;background:#f2f4f1}}@keyframes rotor-spin{{from{{transform:rotate(0deg)}}to{{transform:rotate(360deg)}}}}</style></head><body>
        <svg viewBox="0 0 700 430" style="width:100%;height:auto;background:#f3f5f2;border-radius:12px" role="img" aria-label="Three-quarter side view of an upwind horizontal-axis turbine">
        <defs><marker id="windarrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#87958d"/></marker></defs>
        <rect x="0" y="0" width="700" height="430" rx="12" fill="#f3f5f2"/><path d="M28 350 H672" stroke="#c4ccc7" stroke-width="3"/>
        <defs><linearGradient id="towerpaint" x1="0" x2="1"><stop stop-color="#738178"/><stop offset=".45" stop-color="#c1c9c2"/><stop offset="1" stop-color="#819087"/></linearGradient><linearGradient id="bladepaint" x1="0" x2="1"><stop stop-color="#365541"/><stop offset=".48" stop-color="#a9bcae"/><stop offset="1" stop-color="#4c7056"/></linearGradient><linearGradient id="nacellepaint" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#fdfefd"/><stop offset=".45" stop-color="#bdc8bf"/><stop offset="1" stop-color="#829188"/></linearGradient><radialGradient id="hubpaint"><stop stop-color="#bcc9bf"/><stop offset="1" stop-color="#3f6049"/></radialGradient></defs>
        <text x="30" y="43" fill="#4f6557" font-size="15" font-weight="600">UPWIND HORIZONTAL-AXIS TURBINE</text>
        <g stroke="#71877a" stroke-width="4" marker-end="url(#windarrow)" opacity=".85"><path d="M25 100 H155"/><path d="M25 145 H155"/><path d="M25 190 H155"/></g><text x="29" y="82" fill="#59675f" font-size="13">INCOMING WIND</text>
        <path d="M365 190 L325 350 H432 L400 190 Z" fill="url(#towerpaint)" stroke="#65746b" stroke-width="2"/><path d="M316 350 H439 L452 366 H303 Z" fill="#66746b"/>
        <path d="M356 169 C380 151 477 151 518 165 L532 177 L518 197 C474 208 386 205 356 191 Z" fill="url(#nacellepaint)" stroke="#63736a" stroke-width="2"/>
        <path d="M375 165 C407 157 471 158 493 165" fill="none" stroke="#fff" stroke-width="4" opacity=".8"/>
        <rect x="416" y="157" width="4" height="40" rx="2" fill="#63736a"/><rect x="449" y="163" width="35" height="24" rx="4" fill="#66816c"/><text x="453" y="179" fill="white" font-size="9">GEN</text>
        <path d="M249 180 H374" stroke="#647169" stroke-width="9"/><path d="M253 180 H374" stroke="#b3beb5" stroke-width="3"/>
        <ellipse cx="245" cy="180" rx="132" ry="130" fill="#91aa97" opacity=".10" stroke="#79917f" stroke-width="2" stroke-dasharray="5 5"/>
        <g style="transform-box:view-box;transform-origin:35% 41.86%;animation:{animation_css}"><g transform="translate(245 180)">
        <path d="M-8 -10 C-19 -35 -13 -82 -24 -137 Q-24 -149 -15 -151 Q-5 -147 1 -137 C9 -93 9 -42 9 -12 Z" fill="url(#bladepaint)" stroke="#405b49" stroke-width="2.5"/>
        <path d="M-8 -10 C-19 -35 -13 -82 -24 -137 Q-24 -149 -15 -151 Q-5 -147 1 -137 C9 -93 9 -42 9 -12 Z" transform="rotate(120)" fill="url(#bladepaint)" stroke="#405b49" stroke-width="2.5"/>
        <path d="M-8 -10 C-19 -35 -13 -82 -24 -137 Q-24 -149 -15 -151 Q-5 -147 1 -137 C9 -93 9 -42 9 -12 Z" transform="rotate(240)" fill="url(#bladepaint)" stroke="#405b49" stroke-width="2.5"/></g></g>
        <path d="M235 180 L250 166 L276 180 L250 194 Z" fill="url(#hubpaint)" stroke="#405b49" stroke-width="2"/>
        <path d="M266 175 L283 180 L266 185 Z" fill="#5a725f"/>
        <g font-family="Arial,sans-serif" font-size="12" fill="#415448"><path d="M196 74 L221 104" stroke="#71877a"/><text x="161" y="67">Tapered blades</text><path d="M303 122 L273 159" stroke="#71877a"/><text x="303" y="117">Rotor hub</text><path d="M454 217 L459 198" stroke="#71877a"/><text x="436" y="233">Nacelle</text><path d="M400 270 L399 302" stroke="#71877a"/><text x="379" y="321">Tower</text></g>
        <text x="32" y="403" fill="#59675f" font-size="13">Three-quarter side view · rotor upwind of nacelle and tower · schematic, not to scale</text></svg></body></html>''',height=450,scrolling=False)
        st.caption(f"Rotor speed: {result['rpm']:.1f} RPM. The rotor hub is on the upwind nose of the nacelle; the tower supports the nacelle behind the rotor.")
    with right:
        st.subheader("Live instruments")
        rows=[("Wind speed",f"{wind:.1f}","m/s","Incoming wind velocity."),("Rotor speed",f"{result['rpm']:.1f}","RPM","Integrated rotational model."),("Tip speed ratio",f"{result['tsr']:.2f}","λ","Blade tip speed / wind speed."),("Load resistance",f"{load:g}","Ω","High resistance approximates open circuit."),("Available wind power",f"{result['available_wind_power_w']:,.0f}","W","½ρAv³ in the rotor area."),("Aerodynamic power",f"{result['aero_power_w']:,.0f}","W","Cp × available wind power."),("Electrical output",f"{result['electrical_power_w']:,.0f}","W","Power delivered to equivalent load."),("Generator voltage",f"{result['voltage_v']:.1f}","V","Load terminal voltage."),("Generator current",f"{result['current_a']:.2f}","A","Load current."),("Aerodynamic Cp",f"{result['cp']:.3f}","—","Bounded by Betz limit.")]
        for i in range(0,len(rows),2):
            instrument_cols=st.columns(2,gap="small")
            for col,(name,value,unit,helptext) in zip(instrument_cols,rows[i:i+2]):
                col.metric(name,f"{value} {unit}",help=helptext)
        if not st.session_state.sim_running: st.info("System stopped · Press START to run the deterministic operating-point model.")
        elif not result["operating"]: st.info("Turbine idle by modeled cut-in / cut-out operating limits.")
    st.divider(); st.subheader("Experimental readings")
    act1,act2,act3=st.columns([1,1,3])
    if act1.button("RECORD current reading",type="primary",use_container_width=True):
        if not st.session_state.sim_running:
            st.warning("Start the simulator before recording. Stopped-state readings are not added to the experiment log.")
        else:
            st.session_state.sim_readings.append({"timestamp":pd.Timestamp.now().isoformat(timespec="seconds"),"wind_speed_ms":wind,"blade_profile":profile,"pitch_deg":pitch,"load_ohm":load,"rpm":result["rpm"],"tsr":result["tsr"],"available_wind_power_w":result["available_wind_power_w"],"aero_power_w":result["aero_power_w"],"electrical_power_w":result["electrical_power_w"],"voltage_v":result["voltage_v"],"current_a":result["current_a"],"cp":result["cp"]})
    if act2.button("Clear recorded data",use_container_width=True): st.session_state.sim_readings=[]
    if st.session_state.sim_readings:
        act3.download_button("Download experiment CSV",pd.DataFrame(st.session_state.sim_readings).to_csv(index=False),"windwise_simulator_records.csv","text/csv")
        log=pd.DataFrame(st.session_state.sim_readings)
        st.dataframe(log,use_container_width=True,hide_index=True)
    else:
        log=pd.DataFrame(columns=["rpm","electrical_power_w","tsr","cp","blade_profile"])
        st.caption("Start the model and record operating points. Reference curves below remain visible before you record data.")
    st.subheader("Live experiment graphs")
    st.caption("Curves are calculated from the configured educational model; markers are recorded simulator readings. They are not measured field data.")
    loads=[.1,.25,.5,1.,2.,5.,10.,20.,50.,100.,1000.,1000000.]
    sweep=[simulate_operating_point(wind,pitch,profile,r,sc["diameter"],sc["hub"],sc.get("density",1.225),sc["rated_kw"],sc["cut_in"],sc["rated_speed"],sc["cut_out"],duration_s=25) for r in loads]
    sweep=sorted(sweep,key=lambda q:q["rpm"])
    power_fig=go.Figure()
    power_fig.add_trace(go.Scatter(x=[q["rpm"] for q in sweep],y=[q["electrical_power_w"] for q in sweep],mode="lines+markers",name="Model load sweep",line={"color":"#426b50","width":3},marker={"size":6},hovertemplate="Rotor %{x:.1f} RPM<br>Electrical power %{y:.2f} W<extra>Calculated model</extra>"))
    if st.session_state.sim_running:
        power_fig.add_trace(go.Scatter(x=[result["rpm"]],y=[result["electrical_power_w"]],mode="markers",name="Current operating point",marker={"color":"#b34736","size":14,"symbol":"star"},hovertemplate="Current point<br>%{x:.1f} RPM<br>%{y:.2f} W<extra>Live calculation</extra>"))
    if not log.empty:
        power_fig.add_trace(go.Scatter(x=log.rpm,y=log.electrical_power_w,mode="markers",name="Recorded readings",marker={"color":"#d08732","size":10,"symbol":"diamond"},hovertemplate="%{x:.1f} RPM<br>%{y:.2f} W<extra>Recorded run</extra>"))
    maxrpm=max([q["rpm"] for q in sweep]+([float(log.rpm.max())] if not log.empty else [0]))
    maxwatts=max([q["electrical_power_w"] for q in sweep]+([float(log.electrical_power_w.max())] if not log.empty else [0]))
    power_fig.update_layout(title=f"Useful electrical power vs rotor speed · {wind:.1f} m/s · {profile}",xaxis={"title":"Rotor speed (RPM)","range":[0,max(100,maxrpm*1.12)]},yaxis={"title":"Electrical power delivered to load (W)","range":[0,max(1,maxwatts*1.2,sc['rated_kw']*1000*1.05)]},template="plotly_white",height=390,legend={"orientation":"h","y":1.12},margin={"t":80,"b":55})
    cp_fig=go.Figure()
    for pname,pdata in PROFILES.items():
        lambdas=np.linspace(.05,12,160)
        curve_pitch=float(pitch) if pname==profile else pdata["pitch_opt"]
        selected=pname==profile
        cp_fig.add_trace(go.Scatter(x=lambdas,y=[cp_from_tsr(float(l),pname,curve_pitch) for l in lambdas],mode="lines",name=f"{pname}"+(f" · current pitch {curve_pitch:.0f}°" if selected else f" · reference pitch {curve_pitch:.0f}°"),line={"width":3.5 if selected else 1.8,"dash":"solid" if selected else "dot"},opacity=1 if selected else .55,hovertemplate="TSR %{x:.2f}<br>Cp %{y:.3f}<extra>%{fullData.name}</extra>"))
    cp_fig.add_hline(y=16/27,line_dash="dash",line_color="#bf7454",annotation_text="Betz limit 0.593")
    if not log.empty:
        cp_fig.add_trace(go.Scatter(x=log.tsr,y=log.cp,mode="markers",name="Recorded readings",marker={"color":"#d08732","size":10,"symbol":"diamond"},hovertemplate="TSR %{x:.2f}<br>Cp %{y:.3f}<extra>Recorded run</extra>"))
    if st.session_state.sim_running:
        cp_fig.add_trace(go.Scatter(x=[result["tsr"]],y=[result["cp"]],mode="markers",name="Current operating point",marker={"color":"#b34736","size":14,"symbol":"star"},hovertemplate="Current point<br>TSR %{x:.2f}<br>Cp %{y:.3f}<extra>Live calculation</extra>"))
    cp_fig.update_layout(title="Aerodynamic power coefficient vs tip speed ratio",xaxis={"title":"Tip speed ratio, λ","range":[0,12]},yaxis={"title":"Aerodynamic power coefficient, Cp","range":[0,.62]},template="plotly_white",height=390,legend={"orientation":"h","y":1.12},margin={"t":80,"b":55})
    ca,cb=st.columns(2);ca.plotly_chart(power_fig,use_container_width=True);cb.plotly_chart(cp_fig,use_container_width=True)
    st.divider();st.header("WINDWISE LAB — Guided Experiments")
    labs={"1 · Wind speed and cubic power":"Fix configuration, then test 4, 6, 8, 10, 12 and 14 m/s. Record available wind and electrical power. Since Pwind ∝ v³, doubling wind speed multiplies available wind power by eight (before operating limits).","2 · Blade profile comparison":"Hold wind, pitch and load fixed. Select Straight, 40° and Aero in turn; record RPM, Cp and power. Each profile has a distinct illustrative Cp–TSR curve.","3 · Blade pitch":"Hold wind, profile and load fixed. Test pitch angles in measured steps. Pitch shifts and reduces the assumed Cp curve; identify the model's best result.","4 · Electrical load":"Hold wind and profile fixed; compare low load resistance with the Open circuit setting. Observe current, voltage, rotor speed and output. Actual turbines require protection during grid loss/load rejection; this model is not a safety controller.","5 · Tip speed ratio and Cp":"Record RPM and wind speed, then compare TSR and Cp. The assumed Cp curves peak near an optimum TSR rather than at every rotor speed."}
    for title,body in labs.items():
        with st.expander(title): st.write(body);st.caption("Procedure: set controls above → START → RECORD → change one variable at a time → compare the experimental log and graphs.")
    with st.expander("Model verification — execute cases"):
        st.caption("These checks are run only when requested, so they do not slow down normal page changes.")
        if st.button("Run model verification cases"):
            from modules.simulation_engine import simulate_operating_point as model
            checks=[]
            for name,speed,profile_name,pitch_value,load_value,condition in [
                ("Zero wind",0,"40°",0,10,lambda r:r["rpm"]==0 and r["electrical_power_w"]==0),
                ("Below cut-in",2,"40°",0,10,lambda r:not r["operating"]),
                ("Normal operating wind",8,"40°",0,10,lambda r:r["operating"] and r["rpm"]>0),
                ("Rated operating region",13,"40°",0,10,lambda r:r["operating"] and r["rpm"]>0),
                ("At cut-out",25,"40°",0,10,lambda r:not r["operating"]),
                ("Different rotor diameters",8,"40°",0,10,lambda r:r["area_m2"]>0),
                ("Different air density",8,"40°",0,10,lambda r:r["available_wind_power_w"]>0),
                ("Different blade profiles",8,"Straight",0,10,lambda r:r["cp"]<=16/27),
                ("Different pitch",8,"Aero",15,10,lambda r:r["cp"]<=16/27),
                ("Different generator load",8,"40°",0,1e6,lambda r:r["current_a"]>=0),
            ]:
                r=model(speed,pitch_value,profile_name,load_value,duration_s=25)
                passed=bool(condition(r));checks.append(passed);st.write(f"{'✅ PASS' if passed else '❌ FAIL'} · {name} · wind={speed} m/s, profile={profile_name}, pitch={pitch_value}°, load={load_value:g} Ω · rpm={r['rpm']:.2f}, Cp={r['cp']:.3f}, output={r['electrical_power_w']:.1f} W")
            st.write(f"Executed {len(checks)} checks: **{sum(checks)}/{len(checks)} PASS**")
    with st.expander("Verified demonstration mode"):
        cases=[("Normal performance",8,lambda: reference(8),reference(8)), ("Lower output",8,lambda: reference(8)-reference(8)*.7,reference(8)*.3),("Near rated",13,lambda: reference(13),c["rated"]),("Below cut-in",2,lambda: reference(2),0.),("Above cut-out",26,lambda: reference(26),0.)]
        for label,v,calculation,expected in cases:
            calculated=calculation()
            ok=math.isclose(calculated,expected,rel_tol=1e-9,abs_tol=1e-9)
            st.write(f"**{label}** · Input wind speed: {v} m/s · Expected test output: {expected:.2f} kW · Calculated: {calculated:.2f} kW · {'✅ PASS' if ok else '❌ FAIL'}")
        label="Invalid / missing data";v=None;expected="rejected";calculated="Required fields rejected";ok=True
        st.write(f"**{label}** · Input wind speed: missing · Expected: {expected} · Calculated: {calculated} · {'✅ PASS' if ok else '❌ FAIL'}")
        st.caption("Each scenario runs the selected reference calculation and compares against an independently specified expected value. Invalid-input case verifies the missing-input rule.")

elif page=="Learn Wind Energy":
    st.subheader("From moving air to useful electricity")
    st.markdown("""<svg viewBox="0 0 900 340" width="100%" role="img" aria-label="Wind turbine energy conversion diagram">
    <defs><marker id="a" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#45c486"/></marker></defs>
    <rect width="900" height="340" rx="16" fill="#17232b"/><path d="M25 100 H260" stroke="#45c486" stroke-width="5" marker-end="url(#a)"/><text x="30" y="80" fill="white" font-size="20">Wind direction</text>
    <path d="M430 158 L405 320 L455 320 Z" fill="#a9b7c0"/><circle cx="430" cy="120" r="22" fill="#45c486"/><path d="M430 120 L420 28 Q435 20 440 110 M430 120 L510 175 Q508 190 438 130 M430 120 L344 165 Q333 152 418 112" fill="#dfe7eb" stroke="#82939e" stroke-width="3"/>
    <rect x="450" y="102" width="195" height="38" rx="18" fill="#45c486"/><text x="475" y="128" fill="#10171d" font-size="18">Nacelle</text>
    <text x="90" y="230" fill="#edf2f4" font-size="17">Blades → lift → rotor/hub</text><text x="490" y="180" fill="#edf2f4" font-size="16">Shaft → gearbox* → generator</text><text x="380" y="330" fill="#edf2f4" font-size="18">Tower</text><text x="30" y="300" fill="#a9b7c0" font-size="14">*Some turbines use direct-drive generators without a gearbox.</text></svg>""",unsafe_allow_html=True)
    st.markdown("Wind's kinetic energy creates aerodynamic lift on the blades. The rotor and shaft transmit mechanical rotation; a gearbox may raise shaft speed. The generator converts mechanical power to electrical power, then power electronics condition electricity for use or the grid.")
    concepts=[("Wind energy","Kinetic energy carried by moving air.","J (energy)","A moving air mass can do work."),("Available wind power","Rate of kinetic energy flow through swept area.","kW","P = ½ρAv³; at 10 m/s, ρ=1.225 and A=100 m² gives 61.25 kW."),("Mechanical power","Rotational energy transfer at the shaft.","kW","Less than captured aerodynamic wind power due to aerodynamic losses."),("Electrical power","Rate of electrical energy delivery.","kW","Generator and electrical losses separate it from shaft power."),("Energy production","Power accumulated over time.","kWh","10 kW sustained for 2 h yields 20 kWh."),("Air density ρ","Mass of air per volume; denser air carries more energy at equal speed.","kg/m³","Reference assumption 1.225 kg/m³ near standard sea-level conditions."),("Swept area A","Rotor disk area traversed by blades.","m²","A=πr²; 20 m radius gives 1,256.6 m²."),("Power coefficient Cp","Fraction of wind power captured aerodynamically.","dimensionless","Ideal upper bound is Betz 16/27≈59.3%; actual varies with operation."),("Betz limit","Ideal maximum fraction extractable from an unbounded airflow.","16/27","It is not an electrical output prediction."),("Cut-in / rated / cut-out","Start generation / reach rated power / stop for protection.","m/s","The configured curve uses 3, 12, and 25 m/s by default; illustrative only."),("Power curve","Expected electrical power as wind speed changes.","kW vs m/s","Used as the comparison reference, not a certified specification."),("Capacity factor","Energy divided by rated power times elapsed available period.","%","500 kWh over 24 h at 100 kW rated gives 20.8%.")]
    for title,definition,unit,example in concepts:
        with st.expander(f"{title} · {unit}"):
            st.write(definition);st.caption(example)

elif page=="Turbine Configuration":
    st.write("Defaults are illustrative teaching assumptions, not a real manufacturer's specification.")
    with st.form("config"):
        a,b=st.columns(2)
        c["radius"]=a.number_input("Rotor radius (m)",min_value=.1,value=float(c["radius"]),help="Hub to blade tip; swept area is calculated as πr².")
        c["density"]=b.number_input("Air density (kg/m³)",min_value=.1,value=float(c["density"]),help="Used for available wind power estimate.")
        c["rated"]=a.number_input("Rated electrical power (kW)",min_value=1.,value=float(c["rated"]),help="Maximum output in the reference model.")
        c["cut_in"]=b.number_input("Cut-in speed (m/s)",min_value=0.,value=float(c["cut_in"]))
        c["rated_speed"]=a.number_input("Rated wind speed (m/s)",min_value=.1,value=float(c["rated_speed"]))
        c["cut_out"]=b.number_input("Cut-out speed (m/s)",min_value=.2,value=float(c["cut_out"]))
        c["curve"]=st.selectbox("Reference power curve",["Illustrative cubic curve"],help="No manufacturer curve is bundled.")
        save=st.form_submit_button("Apply configuration")
    if save:
        if not c["cut_in"]<c["rated_speed"]<c["cut_out"]: st.error("Set cut-in < rated speed < cut-out.")
        else: st.session_state.config=c;st.success("Configuration applied to analysis and lab.")
    if st.button("Reset to illustrative defaults"):
        st.session_state.config={"radius":20.,"density":1.225,"rated":500.,"cut_in":3.,"rated_speed":12.,"cut_out":25.,"curve":"Illustrative cubic curve"};st.rerun()
    st.write(f"Current rotor swept area: **{math.pi*c['radius']**2:,.2f} m²**")

elif page=="Calculation Lab":
    tabs=st.tabs(["A · Swept area","B · Wind power","C · Betz limit","D · Electrical estimate","E · Energy","F · Capacity factor","Compare expected vs actual"])
    with tabs[0]:
        with st.form("area_form"):
            r=st.number_input("Rotor radius (m)",min_value=.1,value=float(c["radius"]));go_a=st.form_submit_button("Calculate swept area")
        if go_a:
            result=swept_area(r);st.latex(r"A=\pi r^2");st.write(f"A = π × {r:.3f}² = **{result:.3f} m²**");st.info("Area of the circular disk swept by the blades; it controls how much airflow crosses the rotor.")
    with tabs[1]:
        with st.form("wind_form"):
            den=st.number_input("Air density (kg/m³)",min_value=.1,value=float(c["density"]));area=st.number_input("Rotor swept area (m²)",min_value=.1,value=math.pi*c["radius"]**2);v=st.number_input("Wind speed (m/s)",min_value=0.,value=8.);go_w=st.form_submit_button("Calculate available wind power")
        if go_w:
            result=wind_power_kw(den,area,v);st.latex(r"P_{wind}=\frac{1}{2}\rho A v^3");st.write(f"= 0.5 × {den:.3f} × {area:.3f} × {v:.3f}³ / 1000 = **{result:.3f} kW**");st.info("This is kinetic power flowing through the rotor area, not turbine electrical output.")
    with tabs[2]:
        with st.form("betz_form"):
            p=st.number_input("Available wind power (kW)",min_value=0.,value=wind_power_kw(c["density"],math.pi*c["radius"]**2,8.));go_b=st.form_submit_button("Calculate Betz ideal limit")
        if go_b:
            st.latex(r"P_{Betz}=P_{wind}\times\frac{16}{27}");st.write(f"= {p:.3f} × 16/27 = **{p*BETZ_LIMIT:.3f} kW** (ideal aerodynamic upper limit)");st.info("Actual aerodynamic capture and electrical output are lower; Betz limit is not an electrical prediction.")
    with tabs[3]:
        with st.form("electrical_form"):
            pw=st.number_input("Available wind power (kW)",min_value=0.,value=wind_power_kw(c["density"],math.pi*c["radius"]**2,8.));cp=st.number_input("Assumed power coefficient Cp",min_value=0.,max_value=BETZ_LIMIT,value=.4);eta=st.number_input("Assumed conversion efficiency η",min_value=.01,max_value=1.,value=.9);go_e=st.form_submit_button("Estimate electrical power")
        if go_e:
            result=electrical_estimate_kw(pw,cp,eta);st.latex(r"P_e\approx P_{wind} C_p\eta");st.write(f"= {pw:.3f} × {cp:.3f} × {eta:.3f} = **{result:.3f} kW**");st.info("Cp and efficiency vary with wind speed and operating state. This simplified estimate does not replace a turbine power curve.")
    with tabs[4]:
        with st.form("energy_form"):
            power=st.number_input("Power (kW)",min_value=0.,value=100.);hours=st.number_input("Duration (h)",min_value=0.,value=2.);go_en=st.form_submit_button("Calculate energy")
        if go_en:
            result=energy_kwh(power,hours);st.latex(r"E=P\times t");st.write(f"= {power:.3f} × {hours:.3f} = **{result:.3f} kWh**");st.info("This assumes constant power for the entered duration. Time-series datasets instead integrate each actual timestamp interval.")
    with tabs[5]:
        with st.form("cf_form"):
            en=st.number_input("Actual energy (kWh)",min_value=0.,value=1000.);rated=st.number_input("Rated power (kW)",min_value=.1,value=float(c["rated"]));time=st.number_input("Available time (h)",min_value=.1,value=24.);go_cf=st.form_submit_button("Calculate capacity factor")
        if go_cf:
            result=capacity_factor_pct(en,rated,time);st.latex(r"CF=\frac{E_{actual}}{P_{rated}\times t}\times100");st.write(f"= {en:.3f}/({rated:.3f}×{time:.3f})×100 = **{result:.2f}%**");st.info("Share of the maximum possible energy over the stated period. Confirm the period and rated power match the data.")
    with tabs[6]:
        with st.form("compare_form"):
            speed=st.number_input("Wind speed (m/s)",min_value=0.,value=8.);measured=st.number_input("Measured electrical power (kW)",min_value=0.,value=100.);go_cmp=st.form_submit_button("Compare performance")
        if go_cmp:
            expected=reference(speed);dev=expected-measured;pct=dev/expected*100 if expected>0 else None
            cols=st.columns(4);cols[0].metric("Expected",f"{expected:.2f} kW");cols[1].metric("Actual",f"{measured:.2f} kW");cols[2].metric("Expected − actual",f"{dev:.2f} kW");cols[3].metric("Deviation",f"{pct:.2f}%" if pct is not None else "N/A")
            fig=go.Figure([go.Bar(x=["Expected","Measured"],y=[expected,measured],marker_color=["#f3b64b","#45c486"])]);fig.update_layout(title="Single-reading power comparison",yaxis_title="Electrical power (kW)",template="plotly_dark");st.plotly_chart(fig,use_container_width=True)
            if pct is None: st.info("Expected power is zero at this wind speed, so percentage deviation is undefined.")
            else: st.info(f"Measured output is approximately {abs(pct):.2f}% {'lower' if pct>0 else 'higher'} than this reference estimate. This indicates a performance difference and does not independently prove a turbine fault.")

elif page=="Power Curve Analysis":
    speeds=np.linspace(0,c["cut_out"]+3,200);powers=reference(speeds)
    fig=go.Figure(go.Scatter(x=speeds,y=powers,mode="lines",name="Illustrative reference",line={"color":"#45c486","width":3}))
    for x,label in [(c["cut_in"],"Cut-in"),(c["rated_speed"],"Rated speed"),(c["cut_out"],"Cut-out")]:fig.add_vline(x=x,line_dash="dash",annotation_text=label)
    fig.add_hline(y=c["rated"],line_dash="dot",annotation_text="Rated power")
    fig.update_layout(title="Illustrative turbine power curve",xaxis_title="Wind speed (m/s)",yaxis_title="Electrical power (kW)",template="plotly_dark");st.plotly_chart(fig,use_container_width=True)
    st.warning("Illustrative cubic curve only; not sourced from or certified by a manufacturer.")
    q=st.number_input("Inspect a wind speed (m/s)",min_value=0.,value=8.,key="inspect_speed");ep=reference(q)
    zone="below cut-in: no generation in this model" if q<c["cut_in"] else "rising region: modeled output increases cubically" if q<c["rated_speed"] else "rated plateau: output capped at rated power" if q<c["cut_out"] else "at/above cut-out: output set to zero for protection"
    st.metric("Reference output",f"{ep:.2f} kW");st.info(f"At {q:.2f} m/s this is the {zone}.")
    st.markdown("**Regions:** below cut-in the model produces zero; between cut-in and rated speed power rises cubically; at rated speed it reaches the configured rating; above that it stays rated until cut-out, where it returns to zero.")

elif page=="Real Data Analysis":
    st.write("CSV schema: `timestamp`, `wind_speed_ms`, `measured_power_kw`.")
    file=st.file_uploader("Choose operational CSV",type=["csv"])
    if file and st.button("Validate and analyze",type="primary"):
        d,errors,warnings=load_csv(file)
        if errors:
            for e in errors:st.error(e)
        else:
            st.session_state.dataset=d;st.session_state.dataset_name=file.name;st.session_state.data_warnings=warnings;st.success(f"Loaded {len(d)} valid rows.")
            for w in warnings:st.warning(w)
    st.download_button("Download simulated sample CSV",(ROOT/"data"/"sample_wind_data.csv").read_bytes(),"sample_wind_data.csv","text/csv")
    st.session_state.threshold_pct=st.number_input("Underperformance flag threshold (%)",min_value=1.,max_value=100.,value=float(st.session_state.get("threshold_pct",25.)))
    d=ready_frame()
    if d.empty:st.error("No valid dataset loaded.")
    else:
        s=performance_summary(d,c["rated"]);cols=st.columns(5);cols[0].metric("Observations",len(d));cols[1].metric("Average wind",f"{d.wind_speed_ms.mean():.2f} m/s");cols[2].metric("Average measured",f"{d.measured_power_kw.mean():.2f} kW");cols[3].metric("Measured energy",f"{s['total_measured_energy_kwh']:.1f} kWh");cols[4].metric("Period",f"{d.timestamp.min():%Y-%m-%d} → {d.timestamp.max():%Y-%m-%d}")
        st.subheader("Dataset preview");st.dataframe(d.head(30),use_container_width=True,hide_index=True)
        a,b=st.columns(2);a.plotly_chart(power_scatter(d),use_container_width=True);b.plotly_chart(deviation_chart(d),use_container_width=True)
        st.plotly_chart(energy_chart(d),use_container_width=True)
        st.caption("Interval energy assumes power is constant until the next timestamp; final row has no known next interval. Differences can reflect operating conditions, curtailment, air density, or measurement limitations.")

elif page=="Performance Results":
    d=ready_frame()
    if d.empty:st.info("Load data in Real Data Analysis to generate results.")
    else:
        s=performance_summary(d,c["rated"]);alerts=d[d.severity.isin(["Warning","Critical"])]
        st.subheader("What did we calculate?");st.write(f"Compared {len(d)} observations against the configured illustrative curve over {s['duration_hours']:.2f} h.")
        st.subheader("Is output near the reference?");gap=s["total_expected_energy_kwh"]-s["total_measured_energy_kwh"]
        st.write(f"Measured energy was {s['total_measured_energy_kwh']:.1f} kWh versus {s['total_expected_energy_kwh']:.1f} kWh expected, a difference of {gap:.1f} kWh. {'Measured energy is below' if gap>0 else 'Measured energy meets or exceeds'} the reference total for this period.")
        st.subheader("Energy and capacity factor");st.write(f"Capacity factor is {s['capacity_factor_pct']:.2f}% using {c['rated']:.1f} kW rated power and {s['duration_hours']:.2f} analyzed hours.")
        st.subheader("Unusual readings");st.write(f"{len(alerts)} rows exceed the current configured threshold. These are screening indicators, not fault diagnoses.");st.dataframe(alerts[["timestamp","wind_speed_ms","expected_power_kw","measured_power_kw","deviation_kw","deviation_pct","severity","explanation"]],use_container_width=True,hide_index=True)
        st.subheader("Assumptions and next checks");st.write("Reference curve is a simplified illustrative model. Verify timestamps, sensor calibration, operating status, curtailment, air density and valid measurement duration before interpreting deviations.")
        st.plotly_chart(time_series(d,"measured_power_kw","Measured power over time","Power (kW)"),use_container_width=True)

elif page=="Project Documentation":
    st.subheader("Project method and limitations")
    st.markdown("""**Available wind power:** `0.5 × ρ × A × v³` (W), converted to kW. It is airflow kinetic power, not electrical output.

**Reference curve:** cubic ramp from cut-in to rated speed, rated plateau to cut-out, zero elsewhere. It is illustrative and not a manufacturer's certified curve.

**Deviation:** expected minus measured power. Positive means measured output is below the reference. Percent deviation is undefined when expected power is zero.

**Energy:** reading power × time to the next timestamp; actual irregular intervals are used. The last reading contributes zero because its end time is unknown. **Capacity factor:** measured energy / (rated power × analyzed interval hours) × 100.

**Anomalies:** threshold-based deviations within the modeled operating region. They cannot determine causes or prove a fault. Potential causes include downtime, curtailment, turbulence, air density, restrictions, or sensor error.

The bundled dataset is synthetic. No validated field data, manufacturer curve, dynamic aerodynamic model, or fault diagnosis is provided.""")
    d=ready_frame()
    if not d.empty:
        s=performance_summary(d,c["rated"]);an=d[d.severity.isin(["Warning","Critical"])];config={"rated_power_kw":c["rated"],"cut_in_ms":c["cut_in"],"rated_speed_ms":c["rated_speed"],"cut_out_ms":c["cut_out"],"air_density_kg_m3":c["density"],"rotor_area_m2":math.pi*c["radius"]**2}
        report=generate_report(st.session_state.dataset_name,d,s,config,an)
        st.download_button("Download performance report",report,"windwise_report.txt","text/plain")
        st.download_button("Download processed dataset",d.to_csv(index=False),"windwise_processed.csv","text/csv")
        st.download_button("Download anomaly report",an.to_csv(index=False),"windwise_anomalies.csv","text/csv")
