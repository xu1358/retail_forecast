"""Feature values checked by hand, plus the two leakage tests from the protocol."""
import numpy as np
import pandas as pd

from retail_forecast.features import FEATURES, build_features, training_rows

DATES = pd.date_range("2015-01-01", periods=120)
A_UNITS = [d % 5 for d in range(120)]  # 0, 1, 2, 3, 4, 0, 1, ...
B_UNITS = [0] * 10 + [2] * 110         # product B is first sold on day 10


def toy_panel(a_units=A_UNITS, b_units=B_UNITS):
    rows = []
    for item, units in [("A", a_units), ("B", b_units)]:
        rows.append(pd.DataFrame({
            "item_id": item, "store_id": "S", "date": DATES, "units": units,
            "weekday": DATES.day_name(), "month": DATES.month,
            "event_type_1": np.where(DATES == pd.Timestamp("2015-04-05"), "Religious", None),
            "snap_CA": (DATES.day <= 10).astype(int)}))
    return pd.concat(rows, ignore_index=True)


def row(feats, item, origin, horizon):
    sel = feats[(feats["item_id"] == item) & (feats["origin"] == origin) & (feats["horizon"] == horizon)]
    assert len(sel) == 1
    return sel.iloc[0]


def test_feature_values_by_hand():
    feats = build_features(toy_panel(), [1, 3], warmup_days=56)
    t = 70  # origin = day 70, which sells 70 % 5 = 0 units
    r = row(feats, "A", DATES[t], 3)
    assert r["lag_0"] == 0 and r["lag_1"] == 4 and r["lag_6"] == 4  # days 70, 69, 64
    assert r["mean_7"] == np.float32(np.mean([A_UNITS[d] for d in range(64, 71)]))
    assert r["zero_share_28"] == np.float32(np.mean([A_UNITS[d] == 0 for d in range(43, 71)]))
    assert r["target_lag_7"] == A_UNITS[t + 3 - 7]  # 7 days before the target day 73
    assert r["label"] == A_UNITS[t + 3]
    assert r["weekday"] == DATES[t + 3].day_name()


def test_future_sales_do_not_change_features():
    cut = 80
    changed = A_UNITS[:cut + 1] + [999] * (len(A_UNITS) - cut - 1)  # every day after day 80
    before = build_features(toy_panel(), range(1, 8), warmup_days=56)
    after = build_features(toy_panel(a_units=changed), range(1, 8), warmup_days=56)
    keep = before["origin"] <= DATES[cut]
    pd.testing.assert_frame_equal(before.loc[keep, FEATURES].reset_index(drop=True),
                                  after.loc[after["origin"] <= DATES[cut], FEATURES].reset_index(drop=True))


def test_training_labels_stop_at_the_cutoff():
    feats = build_features(toy_panel(), range(1, 8), warmup_days=56)
    cutoff = DATES[90]
    train = training_rows(feats, cutoff)
    assert train["target_date"].max() <= cutoff
    # A row with an earlier origin but a label after the cutoff exists, and is left out.
    late = feats[(feats["origin"] == DATES[87]) & (feats["horizon"] == 5)]
    assert len(late) == 2 and late.index.isin(train.index).sum() == 0


def test_warm_up_starts_after_first_sale():
    feats = build_features(toy_panel(), [1], warmup_days=56)
    first_origin_b = feats.loc[feats["item_id"] == "B", "origin"].min()
    assert first_origin_b == DATES[10 + 55]  # 56 observed days, counting the first sale day
    assert not feats[FEATURES].isna().any().any()