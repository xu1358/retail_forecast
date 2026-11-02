# Validation summary

All numbers are from `reports/validation_results.md`: 12 weekly origins
(2015-12-06 to 2016-02-21), 150 series, horizons 1 to 7, 12,450 scored forecasts per
method (Christmas Day 2015 not scored). Validation is used only to choose settings and
the deployment candidate; the test weeks give the final results.

## Overall

| Method | MAE | RMSE | Mean signed error | MASE | Runtime (s) |
|---|---:|---:|---:|---:|---:|
| Seasonal naive | 1.5826 | 2.9474 | -0.0341 | 0.8991 | 0.1 |
| Four-week weekday mean | 1.3441 | 2.4277 | -0.0604 | 0.7792 | 0.1 |
| ETS | 1.2793 | 2.3078 | -0.0630 | 0.7475 | 20.8 |
| LightGBM | 1.1987 | 2.2707 | -0.3578 | 0.6672 | 202.0 |
| LightGBM without calendar | 1.1986 | 2.2689 | -0.3547 | 0.6672 | 196.2 |

- **Deployment candidate:** LightGBM, the main method with the lowest validation MAE.
  The ranking is the same with Christmas Day included (LightGBM 1.2041, ETS 1.2875,
  four-week mean 1.3492, seasonal naive 1.5894).
- **Better simple baseline:** the four-week weekday mean.
- **ETS:** no fallbacks and no warnings in 1,800 fits.
- **LightGBM settings:** all 8 grid settings were within 0.6% of each other (best
  validation MAE 1.1921). Following the selection rule, I chose the smallest model:
  15 leaves, 300 trees and a minimum of 150 rows per leaf. With about 1.4 million
  training rows the minimum-leaf limit never binds at 15 leaves, so the settings with
  50 and 150 give the same model.
- **Weekly consistency:** every method beats seasonal naive in all 12 weeks.

## Improvement by zero-share group

Reduction in MAE relative to seasonal naive, with 90% intervals from resampling weeks:

| Method | Low | Mid | High |
|---|---|---|---|
| Four-week weekday mean | +16.6% (14.1 to 19.0) | +14.2% (12.1 to 16.1) | +9.5% (6.3 to 12.6) |
| ETS | +19.8% (17.9 to 21.7) | +21.0% (18.3 to 23.5) | +11.0% (6.8 to 14.4) |
| LightGBM | +23.3% (21.9 to 24.6) | +24.9% (23.3 to 26.4) | +27.4% (23.9 to 30.8) |

Relative to the four-week weekday mean, ETS improves by 3.8%, 7.9% and 1.6% in the
low, mid and high groups (the high-group interval, -1.3% to +4.7%, includes zero),
while LightGBM improves by 8.1%, 12.5% and 19.7%.

## What I take from validation

1. **The gain of the simpler methods shrinks as sales become intermittent; LightGBM's
   does not.** The four-week mean and ETS gain least in the high group, and ETS is no
   better than the four-week mean there. LightGBM's gain is largest in the high group.
2. **LightGBM under-forecasts.** Its mean signed error is -0.36 units a day overall
   (-0.46, -0.35 and -0.25 in the low, mid and high groups), compared with -0.01 to
   -0.15 for ETS. In the high group, -0.25 is large compared with typical sales of
   about 0.6 units a day in the final training year. LightGBM is trained on absolute
   error, so it predicts something close to the median, and for products with zeros on
   most days the median is near zero. MAE rewards this. Two signs that part of its
   advantage comes from this effect: the gap between LightGBM and ETS is 6.3% on MAE
   but only 1.6% on RMSE, and the advantage is largest where zeros are most common.
   I report bias next to MAE in the final results so the trade-off is visible.
3. **The calendar features add nothing measurable.** Removing the event-type and SNAP
   features leaves MAE unchanged (1.1986 versus 1.1987), so LightGBM's advantage does
   not come from that information. This does not isolate the effect of pooling, since
   the two models still differ in their other inputs.
4. **Horizon and weekday cannot be separated.** Every origin is a Sunday, so horizon 1
   is always Monday and horizon 7 always Sunday. The higher errors at horizons 6 and 7
   (for every method) reflect busier weekend days rather than forecasting further
   ahead. Horizons 1 to 5 show no steady decline in accuracy.
5. **Stores agree.** LightGBM reduces MAE relative to seasonal naive by 24.9%, 24.6% and
   23.5% in CA_1, CA_2 and CA_3, and the ranking of methods is the same in every store.

## Frozen for the test period

LightGBM settings (15 leaves, 300 trees, minimum 150 rows per leaf), the ETS fallback
rule, the feature list, clipping, metrics, seeds and thread count, as recorded in
`configs/frozen.yaml`. The test block is run once, and every method is reported.