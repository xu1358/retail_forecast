# Figure captions

Captions for the paper. Numbers come from `reports/test_results.md`,
`reports/validation_results.md`, `reports/bias_by_group.csv` and `docs/eda.md`.

## Main text

**Evaluation design** (`split_timeline`). Models are trained on data from
29 January 2011 and refit at each of 12 weekly validation origins and 12 weekly test
origins (triangles, end of Sunday). Each origin issues forecasts for the following
Monday to Sunday (blocks). Christmas Day 2015, a store closure, is not scored.

**Main result** (`key_figure`). Reduction in test MAE relative to seasonal naive,
(a) by zero-share group and (b) by horizon, for the four-week weekday mean, ETS and
pooled LightGBM. Error bars are 90% intervals from resampling the 12 test weeks. Every
origin is a Sunday, so each horizon is always the same weekday. 150 series and 12,600
forecasts per method.

**Forecast bias** (`bias_by_group`). Test bias as a share of actual sales,
sum(forecast - actual) / sum(actual), by zero-share group; negative values mean
under-forecasting. Error bars are 90% intervals from resampling test weeks. LightGBM,
trained on absolute error, forecasts 9%, 23% and 42% below actual sales in the low,
mid and high groups; the other methods stay within 6%.

**Forecast examples** (`test_examples`). Test-period forecasts from ETS and LightGBM
for the three example products chosen before testing (one per zero-share group, store
CA_1), with actual daily sales as bars. LightGBM follows the weekly pattern less than
ETS for the mid-group product. The high-group product sold nothing in the last seven
weeks of training and the first seven test weeks, then sold again from late April;
neither method anticipates its return.

**Weekly structure by group** (`eda_acf`, if space allows). Median autocorrelation of
daily sales by zero-share group over the final training year, lags 1 to 28. The weekly
peaks at lags 7, 14, 21 and 28 weaken as products become more intermittent.

## Appendix

**Cohort sales over training** (`eda_aggregate`). Daily total sales of the 150 cohort
series with a trailing 28-day mean. Christmas Day (dots) is near zero in every year,
consistent with store closures.

**Weekday and store pattern** (`eda_weekday_store`). Mean units per series-day by
weekday and store over the final training year. Saturday and Sunday are the busiest
days in every store.

**Example products in training** (`eda_examples`). The three example products at
CA_1 over the last 16 weeks of training, showing the zero runs that distinguish the
groups.

**Validation error by week** (`validation_weekly_mae`). Validation MAE of the four main
methods for each of the 12 weekly origins; Christmas Day 2015 is not scored. LightGBM
has the lowest error in every week.

**Test error by week** (`test_weekly_mae`). Test MAE of the four main methods for each
of the 12 weekly origins. Every method beats seasonal naive in all 12 weeks, and
LightGBM has the lowest error in every week.