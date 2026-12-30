
# Frontend Foundation

## Project

- Application: RetailFlow
- Design: Emerald Teal Edition
- Capstone: Demand Forecasting & Replenishment
- Specification: RET-CP-01
- POD: 07
- Sprint: 3

## Official Project Focus

### W6D1 - HTML5 Document Structure

Task: S3-T03

Create a semantic base layout with Bootstrap 5
and CSS variables.

### W6D2 - HTML Forms & Tables

Task: S3-T06

Build the forecast form using HTML5 validation
and submit requests through the Fetch API.

## Implementation

- Eight semantic HTML pages
- Shared sidebar, header and footer
- Bootstrap 5 and Bootstrap Icons
- Emerald Teal light and dark themes
- System theme preference
- Persistent theme and store preferences
- Responsive mobile navigation
- Shared API communication module
- Forecast form with product and store selection
- Fixed eight-week forecast horizon
- Forecast submission and run-status polling
- Loading and error feedback

## Backend Integration

GET /api/v1/products

GET /api/v1/stores

POST /api/v1/forecasts/runs

GET /api/v1/forecasts/runs/{run_id}

Forecast generation covers the network.

The selected product and store determine the
intended result inspection scope.

The forecast endpoint queues a run. The existing
forecast processor executes queued runs.

## Execution

Backend:

    python run.py

Frontend:

    python -m http.server 5500 --bind 127.0.0.1 --directory frontend

Forecast processor:

    python -m scripts.process_forecast

## Verification

Record actual local results before marking complete.

- Backend regression tests: Pending
- API connectivity: Pending
- Forecast submission: Pending
- Forecast processing: Pending
- Desktop layout: Pending
- Tablet layout: Pending
- Mobile layout: Pending
- Theme persistence: Pending
- Store persistence: Pending
- Accessibility checks: Pending

## Remaining Scope

Forecast listing, accuracy reporting, dashboard
metrics, operational pages and full accessibility
review will be implemented in later phases.

No backend business rules were intentionally changed.

## Additional Verification Results

### Automatic Forecast Processing

- Forecast requests are processed automatically by the existing scheduler.
- The forecast queue is checked every two seconds.
- Overlapping processor executions are prevented.
- The verified forecast run completed successfully.
- Forecast records generated: 960.
- Forecast horizon: eight weeks.
- Manual forecast processing is not required while the scheduler is running.

Verified run ID:

65093eeb-80e7-4282-98d5-8e8ec62a05de

### Model Accuracy

The model evaluation was executed using the synthetic dataset.

| Metric | Result |
|---|---:|
| Training records | 17784 |
| Holdout records | 936 |
| Evaluated records | 912 |
| Excluded records | 24 |
| Evaluation coverage | 97.44% |
| Baseline WAPE | 14.42% |
| LightGBM WAPE | 5.09% |
| Selected model WAPE | 5.09% |
| Categories selecting LightGBM | 8/8 |
| Categories below 5% WAPE | 4/8 |

The overall below-5% WAPE target has not been achieved.

These results represent measured performance on synthetic data,
not verified real-world supermarket outcomes.

### Browser Verification

- The dashboard was inspected in Chrome Incognito mode.
- No console warnings or errors were observed during that inspection.
- Earlier content-script warnings were likely browser-extension related.

### Project Naming

- Validation documentation uses descriptive filenames.
- Business rule tests use descriptive filenames.
- Numbered implementation references have been removed from the frontend.
- Existing Git history has been preserved.

## Forecast Results and Accuracy Reporting

The forecast workspace supports independent product and store
selection, optional forecast run selection, weekly forecast
tables, demand summaries and native SVG charts.

Forecast records display SKU ID, product name, store ID,
week start, forecast units, selected model and provisional status.

Prediction explanations display the backend-provided base value,
raw prediction and available feature contributions.

Completed forecast runs notify the result workspace so that
results are requested using the completed run identifier.

The accuracy workspace uses historical holdout evaluation
to compare seasonal naive and LightGBM forecasting performance.

Store-specific accuracy is diagnostic. Model selection remains
category-level.

The WAPE target is strictly below 5 percent. Backend model
acceptance is reported separately from target achievement.

Historical actual-versus-forecast comparisons are separated
from future predictions.

Both workspaces use the existing responsive layout, theme
preferences, store selector and shared API request service.

No additional frontend dependencies are required.
