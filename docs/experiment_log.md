# Experiment log

Every change to the study design after the original plan, with its reason.

| Date | Change | Reason | Effect |
|---|---|---|---|
| 2026-10-20 | Cohort fallback gives spare places to other groups in turn rather than by random draw | Simpler and still deterministic | Not triggered: every group had enough eligible products |
| 2026-10-30 | Research question narrowed to how the gain over seasonal naive changes with zero share | The course guide asks for one sharp question with a key figure decided in advance | No code change; the cohort is already stratified by zero share |
| 2026-10-30 | Week-resampling intervals made part of the core analysis | The course guide requires an uncertainty summary | Bootstrap settings added to `core.yaml` |
| 2026-10-30 | Inventory simulation dropped; quantile intervals only if time allows | Course deadlines | Smaller scope |
| 2026-10-31 | Training-period exploration done as a script (`eda.py`) instead of a notebook | Figures regenerate with one command | None on results |
| 2026-10-31 | Christmas 2015 not scored; validation also reported with it included | Known store closure (see `docs/protocol.md`) | Decided before any forecasts existed |
| 2026-11-01 | LightGBM tie-break: within 1% of the best validation MAE, "faster" means the smaller model (trees x leaves), then the lower MAE | Measured fit time varies between runs, so a time-based tie-break could pick a different setting on a rerun | Decided before the validation grid was run |
| 2026-11-01 | Each LightGBM fit with 600 trees also gives the 300-tree forecasts (first 300 trees) | With a fixed seed and no sampling these are identical to a separate 300-tree model (checked); halves the grid runtime | None on results |
| 2026-11-05 | Added a "forecast zero" reference (MAE of always forecasting zero) to the results | Shows how much of the MAE gain on intermittent products can come from forecasting close to zero; agreed after seeing LightGBM's negative bias on validation | Reference only, not a method; added before the test run |
| 2026-11-05 | Added a figure of forecast bias as a share of sales by group, with week-resampling intervals | Descriptive follow-up after the test run, because the test showed LightGBM's bias growing with intermittency | Added after the test; changes no result and is reported as a supporting analysis |
| 2026-11-25 | Added a decomposition of MAE and of each method's gain over seasonal naive into zero-sales and positive-sales days (`sensitivity.py`) | Early-draft feedback: test whether exact zero matches explain the smaller gains for intermittent products instead of assuming it | Added after the test run; descriptive, uses saved forecasts only, changes no result |
| 2026-11-25 | Added intervals from resampling blocks of 2 and 3 adjacent weeks, the high-minus-low difference in gain, and weeks won by group | Early-draft feedback: resampling single weeks assumes weeks are exchangeable | Sensitivity check after the test run; the reported intervals are unchanged |