# B04 — Baseline forecast execution pipeline

**Task:** Backend correction — F-03 forecasting  
**Commit:** 3d5164f  
**Git message:** feat: Implemented baseline forecast execution pipeline  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Connected queued forecast runs to a working baseline execution pipeline with asynchronous API execution, status tracking, stored eight-week predictions and acceptance tests.

## 2. Why we did it

Previously a forecast request could remain queued because the actual execution was not connected. The frontend needs a real run ID, progress status and forecast results.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `app/api/forecast_routes.py` | Forecast, accuracy and replenishment REST endpoints. |
| Added | `app/forecasting/pipeline.py` | Executes forecast runs, chooses models and persists predictions. |
| Added | `tests/acceptance/test_forecast_pipeline.py` | Automated tests for forecast pipeline. |

## 4. Implementation and workflow

1. POST /api/v1/forecasts/runs validates an eight-week horizon and checks for another active run.
2. Persist a queued ForecastRun and execute in a background thread within Flask app context.
3. Generate sales features; group weekly history by SKU/store and compute category averages.
4. Use the existing baseline calculation, or a provisional category-average × 0.8 when history is below the configured minimum. Append predictions to the in-memory history for later weeks.
5. Store Forecast records associated with the run. Commit completed or roll back and mark failed.
6. Poll GET /api/v1/forecasts/runs/{run_id}; retrieve forecasts through GET /api/v1/forecasts.

## 5. Technical concepts used

Asynchronous processing, Flask app context, UUID, run state machine, recursive forecast, provisional forecast, transaction rollback.

## 6. Testing and validation

400 predictions were produced for 50 SKU/store pairs × 8 weeks. A sample API returned 8 weekly records. Full test suite: 40 passed.

## 7. Limitations and follow-up

In-process threads are not a durable distributed job queue. The active-run query is not a full database-level concurrency lock. B05 added model selection and later adjusted the fixture for the global forecast cutoff.



## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat 3d5164f
git show 3d5164f
```
