# Pooled LightGBM vs seasonal baselines on intermittent retail sales

Final project for Machine Learning for Time Series (University of Pennsylvania, Fall 2026).



**Question.** For seven-day forecasts of 150 Walmart product-store series (M5 data, FOODS_3 in stores CA_1 to CA_3), how does the error reduction of pooled LightGBM and of ETS, relative to seasonal naive, change as a product's share of zero-sales days increases?



Forecasts are made at the end of each Sunday for the next Monday to Sunday, with an expanding-window backtest: 12 weekly validation origins for every choice and 12 test origins run once after freezing the settings. The full design is in `docs/protocol.md` and every later change is in `docs/experiment_log.md`.

## Setup

Python 3.12. On Windows (PowerShell):
```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

On macOS or Linux, use `python3.12 -m venv .venv` and `source .venv/bin/activate`.



Check the setup with the unit tests (17, no data needed): `pytest`

## Data

The data are not included in this repository. Download them from the Kaggle competition [M5 Forecasting - Accuracy](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data) (you need a Kaggle account and must accept the competition rules), and put these three files in `data/raw/`:

- `sales_train_evaluation.csv`
- `calendar.csv`
- `sell_prices.csv`

`docs/data_manifest.json` has the SHA-256 checksums of the files I used (downloaded on 2026-10-19). `prepare` stops if your files are different.

## Reproduce the results from the saved forecasts (a few minutes)

The forecasts for every method are saved in `artifacts/forecasts/` (forecasts only, no actual sales). After placing the data, these commands rebuild the daily panel and recompute every table and figure in the paper without refitting any model:
```
python -m retail_forecast.prepare
python -m retail_forecast.evaluate --split validation
python -m retail_forecast.evaluate --config configs/frozen.yaml --split test
python -m retail_forecast.figures
python -m retail_forecast.sensitivity
```

Expected test MAE: seasonal naive 1.8142, four-week weekday mean 1.5192, ETS 1.4528, LightGBM 1.3703 (`reports/test_results.md`).

## Full pipeline from the raw data

| Step                                          | Command                                                                                                                                                   | Output                                                              |
| --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Data checksums (only for new data)            | `python -m retail_forecast.manifest --retrieved-on YYYY-MM-DD`                                                                                            | `docs/data_manifest.json`                                           |
| Daily panel and data checks                   | `python -m retail_forecast.prepare`                                                                                                                       | `data/processed/`, `docs/data_quality.md`                           |
| Cohort (training data only)                   | `python -m retail_forecast.cohort`                                                                                                                        | `configs/cohort.csv`, `docs/cohort.md`                              |
| Exploration (training data only)              | `python -m retail_forecast.eda`                                                                                                                           | `docs/eda.md`, figures                                              |
| Forecast origins                              | `python -m retail_forecast.splits`                                                                                                                        | `configs/origins.csv`, timeline figure                              |
| Baselines                                     | `python -m retail_forecast.backtest --split validation --methods seasonal_naive weekday_mean_4w`                                                          | `artifacts/forecasts/validation/`                                   |
| LightGBM features                             | `python -m retail_forecast.features`                                                                                                                      | `data/processed/features.parquet`                                   |
| ETS                                           | `python -m retail_forecast.backtest --split validation --methods ets`                                                                                     |                                                                     |
| LightGBM grid (about 30 min)                  | `python -m retail_forecast.tune`                                                                                                                          | `reports/lightgbm_grid.csv`, `configs/lightgbm_selected.yaml`       |
| Selected LightGBM and ablation                | `python -m retail_forecast.backtest --split validation --methods lightgbm lightgbm_no_calendar`                                                           |                                                                     |
| Validation results                            | `python -m retail_forecast.evaluate --split validation`                                                                                                   | `reports/validation_results.md`                                     |
| Freeze settings                               | `python -m retail_forecast.freeze`                                                                                                                        | `configs/frozen.yaml`                                               |
| Test run (once)                               | `python -m retail_forecast.backtest --config configs/frozen.yaml --split test --methods seasonal_naive weekday_mean_4w ets lightgbm lightgbm_no_calendar` | `artifacts/forecasts/test/`                                         |
| Test results                                  | `python -m retail_forecast.evaluate --config configs/frozen.yaml --split test`                                                                            | `reports/test_results.md`                                           |
| Paper figures                                 | `python -m retail_forecast.figures`                                                                                                                       | `reports/figures/`                                                  |
| Sensitivity checks (added after the test run) | `python -m retail_forecast.sensitivity`                                                                                                                   | `reports/test_sensitivity.md`, `reports/figures/test_zero_positive` |

`freeze` needs a clean Git working tree. The test run refuses to run without `configs/frozen.yaml`, if a frozen file has changed, or if test forecasts already exist. My test forecasts are in the repository, so delete `artifacts/forecasts/test/` before rerunning the test block.

## Folders

- `configs/` settings (`core.yaml`), cohort, forecast origins and the frozen test configuration
- `src/retail_forecast/` code
- `tests/` unit tests
- `docs/` protocol, experiment log, data checks and summaries
- `artifacts/forecasts/` saved forecasts (no actual sales) and a run record for each run
- `reports/` result tables and figures

## AI use

I used Claude (Anthropic) to plan the study, to plan, and debug the code, edit and revise the text. The AI-use statement in the paper describes this and the checks I did.