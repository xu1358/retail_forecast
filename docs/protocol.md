# Experiment protocol

Written on 2026-10-31, before any forecasts were produced. Settings are in
`configs/core.yaml`, forecast origins in `configs/origins.csv` and the cohort in
`configs/cohort.csv`. Any later change goes in `docs/experiment_log.md` with its
reason.

## Question

For seven-day forecasts of 150 Walmart product-store series, how does the error
reduction of pooled LightGBM and of ETS, relative to seasonal naive, change as a
product's share of zero-sales days increases?

## Data and cohort

- M5 daily unit sales and calendar, checked in `docs/data_manifest.json`.
- Department FOODS_3 in stores CA_1, CA_2 and CA_3; 50 products x 3 stores = 150
  series, selected with training data only (`docs/cohort.md`).
- Zero-share groups (low, mid, high) are fixed from the final training year and
  never redefined.
- Target: observed daily unit sales. Zeros are kept as recorded. The target is
  observed sales, not unconstrained demand.

## Forecast task

- **Origin:** the end of a Sunday, after that day's sales are recorded.
- **Horizons:** 1 to 7 days (Monday to Sunday). All seven forecasts are issued
  together at the origin and are not updated during the week.
- **Information at origin T:** sales up to and including T, and calendar fields
  for the target dates (weekday, month, event type, SNAP for California), which I
  treat as a known schedule. Prices are not used because the data do not show
  when each price became known.

## Splits

| Role | Dates | Days | Origins |
|---|---|---|---|
| Initial training | 2011-01-29 to 2015-12-06 | d_1 to d_1773 | none |
| Validation targets | 2015-12-07 to 2016-02-28 | d_1774 to d_1857 | 12 Sundays, 2015-12-06 to 2016-02-21 |
| Test targets | 2016-02-29 to 2016-05-22 | d_1858 to d_1941 | 12 Sundays, 2016-02-28 to 2016-05-15 |

Target weeks do not overlap. `python -m retail_forecast.splits` builds the origins
and checks them against the calendar; `reports/figures/split_timeline.png` shows
the design.

## Training rules

1. **Expanding window.** At each origin T, every model is refit using only data
   available by T.
2. **Label cutoff.** A training example with historical origin t and horizon h is
   used only if t + h is no later than T. An example whose origin is before T can
   still leak if its label falls after T.
3. **Series start.** Each series' history starts at its first positive sale.
   Rolling features need 56 observed days after that sale.
4. **Order of operations.** Forecasts are saved before actual sales are joined for
   scoring.
5. **Test period.** Test targets are never used for any choice. Earlier test weeks
   enter later refits only once they are in the past.

## Methods

1. **Seasonal naive:** the forecast for each target day is the sale seven days
   earlier, which is always on or before the origin.
2. **Four-week weekday mean:** the mean of the sales 7, 14, 21 and 28 days before
   the target day.
3. **ETS:** statsmodels `ETSModel` with additive error, no trend and additive
   seasonality with period 7, fit separately for each series at each origin on its
   history since the first sale. A failure (an error or a non-finite forecast) is
   replaced by the four-week weekday mean for that series and origin, flagged and
   counted. Convergence warnings are recorded but are not failures.
4. **Pooled LightGBM:** one model across all series and horizons, objective
   `regression_l1`, learning rate 0.05, `reg_lambda` 1, seed 42, 4 threads and a
   fixed number of trees (no early stopping). The grid has 8 settings:
   `num_leaves` in {15, 31}, `min_child_samples` in {50, 150} and `n_estimators`
   in {300, 600}. Training examples come from every historical daily origin after
   the warm-up, for horizons 1 to 7. Features, all known at the origin T:
   - identity: item, store (both categorical) and horizon
   - recent sales: on T and on T minus 1, 6, 13 and 27 days
   - rolling mean and standard deviation over 7, 28 and 56 days ending at T; zero
     share over 28 and 56 days ending at T
   - target-weekday history: sales 7, 14 and 28 days before the target day
   - target calendar: weekday, month, weekend flag, event type and SNAP for
     California; day of year as sine and cosine
   No target encoding, no scaling and no values after T.
5. **Calendar ablation (secondary):** the selected LightGBM settings without the
   event type and SNAP features.

For every method, negative forecasts are clipped to 0 and forecasts are not
rounded.

## Christmas 2015

Christmas Day 2015 (a Friday in the week of origin 2015-12-20) is a store closure
that is known in advance. Forecasting sales on a day the stores are closed is not
a forecasting task, and one known closure should not decide model selection for a
test period that has no closures. Therefore:

- I do not score the target date 2015-12-25 for any method. It stays in the data
  as recorded and can enter later histories and training labels.
- All other days are scored normally, including days after Christmas where a
  baseline copies the closure (for example, seasonal naive on 2016-01-01). This is
  how those methods behave in practice.
- As a sensitivity check, I also report validation results with 2015-12-25
  included.
- The test period has no Christmas, so test results do not depend on this rule.

## Metrics

- **Primary: MAE** in units over all scored series and target days.
- **MASE:** each series' MAE divided by its mean absolute 7-day difference over
  the initial training period after its first sale, frozen for validation and
  test, then averaged over series. A series with a zero scale has no MASE; I
  report how many and keep them in MAE.
- **Mean signed error** (forecast minus actual): positive means over-forecasting.
- **RMSE** and **runtime** per origin.
- **Relative improvement** = (baseline MAE - model MAE) / baseline MAE x 100,
  against seasonal naive and against the better simple baseline on validation.
- No MAPE, because many actual values are zero.

## Uncertainty

- **Paired weekly comparison:** for each origin week, the MAE difference from
  seasonal naive on identical targets, the number of weeks each method wins, and
  the spread of weekly differences.
- **Intervals:** I resample the 12 test weeks with replacement (each week keeps
  all 150 series), 10,000 times with seed 42, and report a 90% percentile interval
  for the relative improvement overall, by group and by horizon. Forecasts within
  a week are dependent, which is why whole weeks are resampled. With only 12 weeks
  these intervals are a rough guide, and I make no significance claims based on
  the number of forecast rows.

## Selection rules (validation only)

1. **LightGBM settings:** lowest validation MAE among the 8 settings. A setting
   within 1% of the best is preferred if it is faster.
2. **Deployment candidate:** the main method with the lowest validation MAE.
3. **Freeze:** before the test run I write `configs/frozen.yaml` with the cohort
   checksum, origins, features, selected settings, clipping, ETS fallback,
   metrics, seeds and thread count. The test block is then run once, and every
   main method is reported whether or not the candidate wins.
4. **Bugs found after testing** are fixed, logged, and all affected methods are
   rerun the same way.

## Analyses and figures

- Main table: validation MAE, test MAE, test MASE, mean signed error, runtime and
  ETS fallback rate for each method.
- Key figure: test relative MAE improvement over seasonal naive by zero-share
  group, one bar per method with error bars from week resampling; a second panel
  by horizon.
- Supporting: results by store and by week, and forecasts for the three
  preselected example products.

## Pilot

I first run the pipeline on the 10 pilot products (30 series) to check
correctness and runtime only. Nothing is chosen from pilot accuracy. If the
LightGBM grid is too slow, I shrink it before any full validation run and log the
change.

## Checks

- **Future perturbation:** changing sales after an origin cannot change that
  origin's features or forecasts.
- **Label boundary:** every training target date is on or before its fitting
  cutoff.
- **Hand calculation:** both baselines and a few feature values match a small
  series worked out by hand.
- **Coverage:** each method produces 150 x 12 x 7 = 12,600 forecasts per split;
  12,450 are scored in validation after removing Christmas Day.
- **Reproduction:** a clean environment reproduces the stored metric table.