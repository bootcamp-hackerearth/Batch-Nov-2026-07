# B08 — Frontend lookup, dashboard and filtering APIs

**Task:** Backend correction — frontend readiness  
**Commit:** c3f4dc9  
**Git message:** feat: Added frontend lookup dashboard and filtering APIs  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Exposed master-data lookup endpoints, dashboard summary metrics and forecast/recommendation filters so the browser can display actual records instead of hardcoded examples.

## 2. Why we did it

Frontend pages need real SKU, product, store, category and summary data. Filtering at the backend reduces unnecessary data transfer and keeps the UI consistent with business state.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `README.md` | Setup and project workflow documentation. |
| Modified | `app/__init__.py` | Application factory and blueprint registration. |
| Added | `app/api/dashboard_routes.py` | Dashboard counts and forecast run summary. |
| Modified | `app/api/forecast_routes.py` | Forecast, accuracy and replenishment REST endpoints. |
| Added | `app/api/master_routes.py` | SKU, store and category lookup endpoints. |
| Added | `tests/acceptance/test_frontend_apis.py` | Automated tests for frontend apis. |

## 4. Implementation and workflow

- GET /api/v1/skus returns active lookup data (SKU ID, product name, category, supplier settings), with category/search filters.
- GET /api/v1/stores returns store ID, name, region and format; supports search. GET /api/v1/categories returns distinct categories.
- GET /api/v1/dashboard/summary returns inventory-independent entity counts, weekly/daily sales, forecast runs, latest forecast and recommendation status counts.
- Forecasts accept optional model and provisional filters; recommendations accept status (including all), SKU/store and search.
- Register new Blueprints in create_app; keep UI independent from database query implementation.

## 5. Technical concepts used

REST GET, query parameters, JSON serialization, SQLAlchemy query filters/joins, aggregation, Blueprint registration.

## 6. Testing and validation

Fixed a self-import circular dependency in dashboard_routes.py. Verified all lookup and filter APIs, including invalid model/provisional/status returning 400. 7 frontend API acceptance tests and 61 total tests passed.

## 7. Limitations and follow-up

Dashboard summary is global; store-scoped frontend views must not present global totals as store counts. Category-level accuracy is also not store-specific. Lookup lists and recommendation results do not yet imply full server-side pagination.



## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat c3f4dc9
git show c3f4dc9
```
