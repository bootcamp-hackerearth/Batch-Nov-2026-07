# B05 — LightGBM forecasting and model selection

**Task:** Backend correction — ML and forecast accuracy  
**Commit:** 4e38261  
**Git message:** feat: Added LightGBM forecasting and model accuracy evaluation  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Added category-level LightGBM forecasting, time-based evaluation against the statistical baseline and a fallback to baseline when ML is not better or cannot be trained. Saved per-run model metadata and artifacts.

## 2. Why we did it

A more complex model is useful only when it improves accuracy. A time-ordered holdout makes the comparison more realistic, and storing run-specific metadata keeps reports tied to actual executions.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `.gitignore` | Excludes local secrets, generated artifacts and caches. |
| Modified | `app/api/forecast_routes.py` | Forecast, accuracy and replenishment REST endpoints. |
| Added | `app/forecasting/ml_model.py` | Category model training, selection and saved artifacts. |
| Modified | `app/forecasting/pipeline.py` | Executes forecast runs, chooses models and persists predictions. |
| Added | `generate_ml_sample_sales.py` | Generates synthetic long-history weekly sales for testing ML. |
| Added | `requirements.txt` | Python dependency declarations. |
| Modified | `tests/acceptance/test_forecast_pipeline.py` | Automated tests for forecast pipeline. |
| Added | `tests/unit/test_ml_selection.py` | Automated tests for ml selection. |

## 4. Implementation and workflow

- Generate reproducible synthetic sample sales: 164 weeks × 10 SKUs × 5 stores = 8,200 records in the test DB.
- Generate lag_1w, lag_4w, lag_52w, rolling_mean_4w, week_of_year, promo_flag and holiday_flag.
- Use 104 training weeks and a separate 8-week holdout. Evaluate predictions for the same held-out records; WAPE comparison is `model_wape < baseline_wape`.
- Retrain an accepted model using latest 104 weeks for deployment, predict recursively for the next eight weeks, otherwise use baseline. Retain provisional handling for low-history pairs.
- Store model and JSON metadata under a database- and run-specific artifact location; exclude generated artifacts from Git.
- GET /api/v1/accuracy?category=... reports run ID, model selection, baseline/model WAPE and evaluated records.

## 5. Technical concepts used

Supervised regression, lagged features, train/holdout split, leakage avoidance, recursive forecasting, model selection, fallback and artifact persistence.

## 6. Testing and validation

- LightGBM 4.6.0 installed and pip check passed.
- Test run generated 400 forecasts. Grocery: 5.4% baseline vs 3.4% ML; Electronics 5.6% vs 3.9%; Personal Care 5.0% vs 3.6%.
- After a fresh run, Grocery accuracy returned accepted=true, selected_model=lightgbm. 43 tests passed.

## 7. Limitations and follow-up

These scores are from synthetic sample data, not real-world production performance. Old forecast runs without run-specific model metadata can return baseline-only reports. Model artifacts are local and must be regenerated for a fresh installation.


## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat 4e38261
git show 4e38261
```
