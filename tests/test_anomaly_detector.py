import pandas as pd

from modules.anomaly_detector import detect_anomalies


def test_threshold_and_operating_region():
    data = pd.DataFrame({"wind_speed_ms":[10,10,2],"expected_power_kw":[100,100,0],"measured_power_kw":[70,40,0],"deviation_kw":[30,60,0]})
    result = detect_anomalies(data, 25, 3, 25)
    assert result.severity.tolist() == ["Warning", "Critical", "Normal"]
