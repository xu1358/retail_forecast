# Baseline checkpoint: validation results

## What I have done

- Built and checked the data: M5 sales verified with checksums, a daily panel for
  FOODS_3 in CA_1 to CA_3, and a cohort of 50 products x 3 stores = 150 series chosen
  with training data only and stratified into low, mid and high zero-share groups.
- Explored the training period (`docs/eda_findings.md`) and fixed the full
  experiment protocol before producing any forecast (`docs/protocol.md`).
- Implemented the two course baselines and a backtest that saves forecasts before
  joining actual sales, plus scoring with MAE, RMSE, mean signed error, MASE, results
  by group, horizon, store and week, and intervals from resampling whole weeks.
- Tests: baseline forecasts match a small series worked out by hand, changing sales
  after an origin does not change that origin's forecasts, and the metrics match
  hand calculations (7 tests pass).

## Setup

12 weekly origins (Sundays, 2015-12-06 to 2016-02-21), horizons 1 to 7, 150 series:
12,600 forecasts per method. Christmas Day 2015, a known store closure, is not scored
(12,450 scored forecasts per method), as fixed in the protocol.

- **Seasonal naive:** sales on the same weekday one week earlier.
- **Four-week weekday mean:** the mean of the same weekday over the previous four
  weeks.

## Results (validation)

| Method | MAE | Mean signed error | MASE |
|---|---:|---:|---:|
| Seasonal naive | 1.5826 | -0.0341 | 0.8991 |
| Four-week weekday mean | 1.3441 | -0.0604 | 0.7792 |

Improvement of the four-week weekday mean over seasonal naive (lower MAE), with 90%
intervals from resampling the 12 weeks:

| Zero-share group | Improvement | 90% interval |
|---|---:|---|
| All series | +15.1% | +13.5% to +16.5% |
| Low | +16.6% | +14.1% to +19.0% |
| Mid | +14.2% | +12.1% to +16.1% |
| High | +9.5% | +6.3% to +12.6% |

The four-week weekday mean has lower MAE than seasonal naive in all 12 validation
weeks (`reports/figures/validation_weekly_mae.png`). Full tables by group, horizon,
store and week are in `reports/validation_results.md`.

## What the results show

1. **Averaging beats copying.** Taking the mean of four same-weekday values removes
   much of the day-to-day noise that seasonal naive copies from a single day. The
   gain is consistent: 12 of 12 weeks, with an interval well above zero.
2. **The gain shrinks as sales become intermittent.** The improvement falls from
   16.6% in the low group to 9.5% in the high group. A likely reason is how MAE
   treats zeros: when most days are zero, seasonal naive often copies a zero and is
   exactly right on those days, while an average gives small positive forecasts that
   miss on every zero day. This is the same pattern my main question asks about for
   ETS and LightGBM, so it is a useful early signal. It comes from validation only;
   the test period decides the final answer.
3. **Both baselines slightly under-forecast** (mean signed error of -0.03 and -0.06
   units a day, small compared with an MAE of 1.3 to 1.6). One possible contributor
   is the Christmas closure entering the history: seasonal naive copies it onto 1
   January, and the four-week mean includes it for four Fridays. I have not verified
   this.
4. **Weekly pattern.** Both methods have higher error in the week of Christmas
   (origin 20 December). Seasonal naive has its largest error in the week from origin
   7 February, which includes Valentine's Day and follows Super Bowl Sunday; this is
   only a coincidence in timing, not an established cause.
5. **MASE below 1** for seasonal naive means its validation errors are slightly
   smaller than its average one-week-ahead error over the training period.

The four-week weekday mean is the stronger simple baseline on validation, so I will
report the later models' gains against both seasonal naive and the four-week mean.

## Next steps

1. LightGBM feature builder with leakage tests (future perturbation and the
   training-label cutoff).
2. ETS with the fallback rule, and the pooled LightGBM grid on the 10-product pilot
   for runtime, then on all 150 series over the validation weeks.
3. Select LightGBM settings and the deployment candidate on validation, freeze the
   configuration, then run the 12 test weeks once.