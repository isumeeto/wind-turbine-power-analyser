import pytest
from modules.simulation_engine import BETZ_LIMIT, PROFILES, cp_from_tsr, generator_readings, simulate_operating_point, swept_area_m2

def test_swept_area_hub_and_diameter():
    assert swept_area_m2(10,0)==pytest.approx(78.5398)
    assert swept_area_m2(20,2)>swept_area_m2(10,0)

def test_cp_profiles_pitch_and_betz():
    values=[cp_from_tsr(lam,name,PROFILES[name]["pitch_opt"]) for name,lam in [("Straight",2.5),("40°",3.8),("Aero",5.8)]]
    assert len(set(values))==3
    assert cp_from_tsr(3.8,"40°",50)!=cp_from_tsr(3.8,"40°",40)
    assert all(0<=cp<=BETZ_LIMIT for cp in values)

def test_generator_open_and_loaded():
    open_c=generator_readings(10,1e9); loaded=generator_readings(10,2)
    assert open_c["current_a"]<loaded["current_a"]
    assert open_c["electrical_power_w"]<loaded["electrical_power_w"]

def test_stopped_simulation_has_zero_rotor_and_generator_readings():
    r=simulate_operating_point(8,55,"Straight",.5,duration_s=0)
    assert r["rpm"]==0 and r["electrical_power_w"]==0
    assert r["voltage_v"]==0 and r["current_a"]==0

@pytest.mark.parametrize("speed,operating",[(0,False),(2.9,False),(8,True),(26,False)])
def test_operating_regions(speed,operating):
    r=simulate_operating_point(speed,40,"40°",.5,duration_s=5)
    assert r["operating"] is operating
    if not operating: assert r["rpm"]==0 and r["electrical_power_w"]==0

def test_profile_and_pitch_change_response():
    a=simulate_operating_point(9,55,"Straight",.5,duration_s=15)
    b=simulate_operating_point(9,30,"Aero",.5,duration_s=15)
    c=simulate_operating_point(9,15,"Aero",.5,duration_s=15)
    assert a["cp"]!=b["cp"] and b["cp"]!=c["cp"]
