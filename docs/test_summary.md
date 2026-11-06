# Test results summary

All numbers are from `reports/test_results.md`. The test block was run once with the
configuration frozen on validation (`configs/frozen.yaml`): 12 weekly origins
(2016-02-28 to 2016-05-15), 150 series, horizons 1 to 7, 12,600 scored forecasts per
method. No test date was excluded.

## Answer to the research question

Pooled LightGBM reduced MAE relative to seasonal naive by about a quarter in every
zero-share group (24.8%, 24.5% and 23.1% in the low, mid and high groups), so its gain
barely changes as sales become more intermittent. ETS reduced MAE by about 21% in the
low and mid groups but only 14.3% in the high group, where it was hardly better than
the four-week weekday mean. LightGBM's accuracy comes with systematic
under-forecasting that grows with intermittency: in the high group its forecasts are
on average 42% below actual sales.

## Overall

| Method | MAE | RMSE | Mean signed error | MASE | Runtime (s) |
|---|---:|---:|---:|---:|---:|
| Seasonal naive | 1.8142 | 3.0613 | -0.0182 | 1.1030 | 0.1 |
| Four-week weekday mean | 1.5192 | 2.5027 | -0.0539 | 0.9376 | 0.1 |
| ETS | 1.4528 | 2.4141 | -0.0188 | 0.8998 | 21.7 |
| LightGBM | 1.3703 | 2.3687 | -0.4076 | 0.8252 | 236.6 |
| LightGBM without calendar | 1.3717 | 2.3716 | -0.4105 | 0.8256 | 215.9 |
| Forecast zero (reference) | 2.5163 | 4.7721 | -2.5163 | 1.2077 | |

- LightGBM, the deployment candidate chosen on validation, has the lowest test MAE:
  24.5% below seasonal naive (90% interval 23.2% to 25.6%) and 9.8% below the
  four-week weekday mean (8.5% to 11.0%). ETS is 19.9% below seasonal naive and 4.4%
  below the four-week mean.
- Every method beats seasonal naive in all 12 test weeks. In the weekly figure
  (`reports/figures/test_weekly_mae.png`), LightGBM has the lowest error in every week,
  although its lead over ETS is small in the weeks from 20 March and 8 May.
- The ranking of methods is the same as on validation.

## Improvement by zero-share group

Reduction in MAE relative to seasonal naive (90% intervals from resampling weeks):

| Method | Low | Mid | High |
|---|---|---|---|
| Four-week weekday mean | +17.0% (14.5 to 19.7) | +16.7% (14.9 to 18.5) | +12.8% (9.3 to 16.0) |
| ETS | +20.5% (18.3 to 22.5) | +21.8% (20.3 to 23.3) | +14.3% (11.0 to 17.2) |
| LightGBM | +24.8% (22.9 to 26.8) | +24.5% (22.9 to 26.0) | +23.1% (18.8 to 27.4) |
| Forecast zero (reference) | -68.0% | -12.2% | +9.3% (4.4 to 14.2) |

Relative to the four-week weekday mean, ETS improves by 4.2%, 6.1% and 1.7% (high-group
interval 0.0% to 3.4%), and LightGBM by 9.4%, 9.3% and 11.9%.

## What the test results show

1. **LightGBM's gain holds across intermittency; ETS's does not.** LightGBM's
   improvement differs by less than two percentage points across groups, with
   overlapping intervals. ETS loses about seven points in the high group. On
   validation, LightGBM's gain was largest in the high group (27.4%); on test it is
   about the same in every group, so I do not claim that LightGBM helps intermittent
   products more, only that its gain does not shrink.
2. **Forecasting zero is a strong yardstick for intermittent products.** In the high
   group, always forecasting zero beats seasonal naive by 9.3%, so part of any MAE gain
   there can be reached by predicting no sales. LightGBM's 23.1% is well beyond that,
   and it beats the zero forecast's MAE in every group, so its advantage is not only
   from forecasting zero.
3. **LightGBM under-forecasts, most of all for intermittent products.** The MAE of the
   zero forecast equals mean actual sales, so I can express bias as a share of sales.
   LightGBM's forecasts are below actual sales by 16% overall: 9% in the low group, 23%
   in the mid group and 42% in the high group. ETS is within about 4% of actual sales
   in every group (1.4% in the high group). Training on absolute error makes LightGBM forecast something close
   to the median, which is near zero for products with many zero days. MAE rewards
   this, but a planner ordering stock from these forecasts would order too little. The
   gap between LightGBM and ETS is 5.7% on MAE but only 1.9% on RMSE, which fits this
   explanation.
4. **The calendar features still add nothing.** Without event type and SNAP, test MAE
   is 0.1% higher (1.3717 versus 1.3703), even though the test period includes Easter
   and Mother's Day.
5. **Horizon is weekday.** Every origin is a Sunday, so horizons 6 and 7 are Saturday
   and Sunday, the busiest days, and all methods have their largest errors there. On
   Sundays (horizon 7) ETS is slightly more accurate than LightGBM (MAE 1.7282 versus
   1.7431), which fits LightGBM's under-forecasting being most costly on high-sales
   days.
6. **Stores agree.** LightGBM reduces MAE relative to seasonal naive by 25.3%, 24.8% and
   23.5% in CA_1, CA_2 and CA_3, and ETS by 21.7%, 19.7% and 18.6%.
7. **Overall error is higher on test than on validation** for every method (for
   example, seasonal naive MAE 1.8142 versus 1.5826). Mean sales in the test weeks are
   2.52 units per series-day (the zero forecast's MAE), so part of this reflects
   higher sales in spring.

## Limitations

- 150 series from one department in three California stores, and 12 test weeks; the
  intervals treat weeks as exchangeable, which is a rough approximation.
- The target is observed sales, so long zero runs may reflect unavailability rather
  than no demand.
- Bias as a share of sales is an average over all forecasts in a group; individual
  products can differ.
- The calendar ablation removes only event type and SNAP, so it does not isolate the
  effect of pooling.