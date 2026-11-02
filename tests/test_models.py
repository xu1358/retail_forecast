"""ETS and LightGBM: future sales cannot change a forecast, and the ETS fallback works."""
import numpy as np
import pandas as pd

import retail_forecast.models as models
from retail_forecast.baselines import baseline_forecast, to_wide
from retail_forecast.features import FEATURES, build_features

DATES = pd.date_range("2015-01-01", periods=200)
ORIGIN = DATES[160]
ETS = {"error": "add", "trend": None, "seasonal": "add", "seasonal_periods": 7}
LGB = {"objective": "regression_l1", "learning_rate": 0.05, "reg_lambda": 1.0, "seed": 42, "num_threads": 1}
SETTING = {"num_leaves": 7, "min_child_samples": 20}


def toy_panel(change_after_origin=False):
    rng = np.random.default_rng(0)
    rows = []
    for item, rate in [("A", 3.0), ("B", 1.0), ("C", 0.4)]:
        units = rng.poisson(rate * (1 + 0.3 * (DATES.day_of_week >= 5)))
        if change_after_origin:
            units = np.where(DATES > ORIGIN, 999, units)
        rows.append(pd.DataFrame({
            "item_id": item, "store_id": "S", "date": DATES, "units": units,
            "weekday": DATES.day_name(), "month": DATES.month, "event_type_1": None,
            "snap_CA": (DATES.day <= 10).astype(int)}))
    return pd.concat(rows, ignore_index=True)


def test_ets_ignores_sales_after_origin():
    before = models.ets_forecast(to_wide(toy_panel()), ORIGIN, range(1, 8), ETS, n_jobs=1)
    after = models.ets_forecast(to_wide(toy_panel(True)), ORIGIN, range(1, 8), ETS, n_jobs=1)
    pd.testing.assert_frame_equal(before, after)


def test_ets_failure_uses_four_week_mean(monkeypatch):
    def broken(*args, **kwargs):
        raise ValueError("simulated failure")
    monkeypatch.setattr(models, "ETSModel", broken)
    wide = to_wide(toy_panel())
    fc = models.ets_forecast(wide, ORIGIN, range(1, 8), ETS, n_jobs=1)
    backup = baseline_forecast(wide, ORIGIN, range(1, 8), "weekday_mean_4w")
    assert fc["fallback"].all()
    assert np.allclose(fc["forecast"].to_numpy(), backup["forecast"].to_numpy())


def test_lightgbm_ignores_sales_after_origin():
    runs = []
    for changed in (False, True):
        feats = build_features(toy_panel(changed), range(1, 8), warmup_days=56)
        out, _ = models.lightgbm_forecast(feats, ORIGIN, LGB, SETTING, FEATURES, [30])
        runs.append(out[30])
    pd.testing.assert_frame_equal(runs[0], runs[1])