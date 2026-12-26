import pandas as pd

from ui.lib.analytics import time_kpis


def test_time_savings():
    frame = pd.DataFrame({"manual_minutes": [6.0, 4.0],
                          "app_minutes": [1.0, 1.0], "saved": [5.0, 3.0]})
    result = time_kpis(frame)
    assert result["saved"] == 4 and result["reduction"] == 80
