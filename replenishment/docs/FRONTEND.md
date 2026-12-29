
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
