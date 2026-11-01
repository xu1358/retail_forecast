# Findings from the training-period exploration

All numbers come from `python -m retail_forecast.eda` (see `docs/eda.md` and
`reports/figures/`) and use data through 2015-12-06 only. Per-series statistics
cover the final training year (2014-12-07 to 2015-12-06).

## What I found

1. **Weekly pattern.** Sales peak at the weekend. Sunday is the busiest day and
   Thursday the quietest, with a ratio of 1.55. Saturday and Sunday are the two
   busiest days in all three stores, and the shape of the week is similar across
   stores (`eda_weekday_store.png`). This supports weekly seasonal baselines and a
   7-day seasonal period for ETS.

2. **Store level.** Mean units per series-day are 3.13 in CA_3, 2.20 in CA_1 and
   1.34 in CA_2, so the same products sell about 2.3 times as much in CA_3 as in
   CA_2. Store identity is therefore an important input for a pooled model, and
   absolute errors will be largest in CA_3. A scaled metric (MASE) is needed to
   compare series fairly.

3. **Level changes.** The cohort total does not follow a smooth trend
   (`eda_aggregate.png`). It rose during 2011, partly because some cohort products
   only started selling that year, and afterwards moved up and down within years
   (the trailing 28-day mean ranges from roughly 260 to 500 units a day between
   2012 and 2015, with highs in spring 2012 and mid 2014). Methods need to follow
   the recent level, which ETS does through its level term and LightGBM through
   recent rolling means.

4. **Christmas.** Christmas Day is the most unusual day in every training year,
   with a cohort total near zero (ratio 0.00 to the previous 28 days) in 2011 to
   2014, which is consistent with store closures. No other day comes close: the
   next lowest is at half its recent level and has no calendar event. Christmas
   2015 falls in the validation period, so I decide how to handle it in the
   protocol before looking at validation results.

5. **Zeros and zero runs.** The three zero-share groups differ in more than their
   share of zeros:

   | Group | Mean units/day | Median zero share | Median longest zero run | Median lag-7 autocorrelation |
   |---|---:|---:|---:|---:|
   | low | 4.63 | 22.2% | 7 days | 0.17 |
   | mid | 1.36 | 44.1% | 11 days | 0.14 |
   | high | 0.59 | 67.9% | 42 days | 0.08 |

   Runs of zeros this long, especially the 42-day median in the high group, are
   long compared with the products' average sales. Some zeros may therefore
   reflect periods when a product was not on the shelf rather than days with no
   demand. The data cannot confirm this, so I keep zeros as observed sales. The
   high-group example (FOODS_3_544 at CA_1, 69% zero days) sold nothing for about
   the last seven weeks of training, so every method is likely to forecast close
   to zero for it at the first validation origin. Even the low-group example
   (FOODS_3_598 at CA_1, 28% zero days) shows multi-day gaps between otherwise
   regular sales (`eda_examples.png`).

6. **Autocorrelation.** Day-to-day dependence is weak at the product-store level:
   every median autocorrelation is below 0.2 (`eda_acf.png`). The low group has the
   clearest weekly structure, with peaks at lags 7, 14, 21 and 28. The weekly peak
   is smaller in the mid group and largely absent in the high group, where lag 7
   is no higher than the neighboring lags. Small positive values at most lags in
   all groups are consistent with slowly changing sales levels, including long
   zero runs.

## What this means for the study

- **The main question.** Seasonal naive copies a single day from the previous
  week, and the weekly signal it relies on weakens as products become more
  intermittent. How much the averaging methods (four-week mean, ETS, LightGBM)
  improve on it in each group is exactly what the key figure will show. This is a
  question for the test results, not an assumption.
- **MAE and intermittent series.** For a series with zeros on more than half of
  days, the forecast that minimizes absolute error is close to zero. A model
  trained on absolute error can therefore score well on MAE while under-predicting
  total sales. I report mean signed error next to MAE so this is visible.
- **Store differences.** I include store identity as a LightGBM input and report
  MASE alongside MAE.
- **Level changes.** I use an expanding training window with weekly refits and
  trailing (past-only) rolling features.
- **Christmas.** I set the rule for Christmas 2015 in the protocol, before any
  validation results exist.
- **Limitation for the paper.** Observed sales do not separate low demand from
  unavailability, and the long zero runs make this especially relevant for the
  high group.

## Draft text for the paper (Data section)

Over the final training year, the 150 series show a clear weekly cycle: Sunday
sales are 1.55 times those on Thursday, the quietest day, and Saturday and Sunday
are the busiest days in every store. Store levels differ widely (3.13, 2.20 and
1.34 units per series-day in CA_3, CA_1 and CA_2). The cohort total shifts level
within years rather than following a smooth trend, and Christmas Day is near zero
in every training year, consistent with store closures. The zero-share groups
differ in more than their share of zeros: mean sales fall from 4.63 to 1.36 and
0.59 units a day, the median longest run of zero days rises from 7 to 11 and 42
days, and the median lag-7 autocorrelation falls from 0.17 to 0.14 and 0.08. The
weekly signal that seasonal baselines rely on therefore weakens as sales become
more intermittent, which motivates comparing methods separately by group.

## Figures for the paper

- Main text candidate: `eda_acf.png`, because it shows the weekly signal weakening
  with intermittency, which motivates the research question.
- Appendix: `eda_weekday_store.png`, `eda_aggregate.png` and `eda_examples.png`.
  The example figure is reused later with test forecasts added for the same
  preselected products.