"""Metrics checked by hand."""
import numpy as np
import pandas as pd
import pytest

from retail_forecast.metrics import mase_scales, summarize, week_bootstrap


def test_mase_scale_starts_at_first_sale():
    dates = pd.date_range("2015-01-01", periods=17)
    units = [0, 0, 0] + list(range(1, 15))  # three days before the product is sold
    panel = pd.DataFrame({"item_id": "A", "store_id": "S", "date": dates, "units": units})
    scale = mase_scales(panel, dates[-1], period=7)["scale"].iloc[0]
    # After the first sale the series is 1, 2, ..., 14, so every 7-day difference is 7.
    assert scale == 7.0


def test_summary_by_hand():
    df = pd.DataFrame({"item_id": "A", "store_id": "S", "method": "m",
                       "forecast": [1, 2, 3, 4], "actual": [0, 2, 5, 4], "scale": 2.0})
    s = summarize(df, ["method"]).iloc[0]
    # Errors are 1, 0, -2 and 0.
    assert s["mae"] == 0.75
    assert s["bias"] == -0.25
    assert s["rmse"] == pytest.approx(np.sqrt(5 / 4))
    assert s["mase"] == 0.375


def test_week_bootstrap_is_reproducible():
    rows = []
    for w, origin in enumerate(pd.date_range("2016-01-03", periods=12, freq="7D")):
        for method, err in [("seasonal_naive", 2 + w % 3), ("other", 1 + w % 2)]:
            rows.append({"origin": origin, "method": method, "forecast": err, "actual": 0})
    df = pd.DataFrame(rows)
    a = week_bootstrap(df, "seasonal_naive", 2000, 42, 0.9)
    b = week_bootstrap(df, "seasonal_naive", 2000, 42, 0.9)
    pd.testing.assert_frame_equal(a, b)
    r = a.iloc[0]
    assert r["low"] <= r["improvement"] <= r["high"]