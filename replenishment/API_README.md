# Demand Forecasting and Replenishment API

## 1. Overview

Flask serves the REST APIs and the static web interface. The backend imports daily sales and aggregates weekly history, produces eight-week demand forecasts, evaluates baseline and LightGBM accuracy, calculates replenishment quantities, and supports inventory and approval workflows.

**Stack:** Python 3.10, Flask, MySQL, Flask-SQLAlchemy, Flask-Migrate (Alembic), PyMySQL, LightGBM, APScheduler, pytest and Postman.

## 2. Setup and configuration

From the `replenishment` directory in Windows CMD:

```cmd
python -m pip install -r requirements.txt
python -m pip check
```

Follow the main README for a fresh MySQL schema: initialize the original ten tables from the SQL scripts in order, stamp the baseline revision `2a0232e19995` only after verifying the original schema, then apply subsequent migrations. Do not repeat the initial schema scripts or stamp on an existing database.

Create a local `.env` from `.env.example` if one does not already exist. Never overwrite existing credentials or commit the file.

| Setting | Default / purpose |
|---|---|
| DB_HOST / DB_PORT | localhost / 3306 |
| DB_USER / DB_PASSWORD | root / local password |
| DB_NAME | replenishment_db |
| DATABASE_URL | Optional full connection override (takes precedence) |
| SECRET_KEY | Local secret |
| FORECAST_HORIZON_WEEKS | 8 |
| SERVICE_LEVEL_Z | 1.65 |
| APPROVAL_THRESHOLD_INR | 50000 |
| MIN_HISTORY_WEEKS | 8 |
| TIMEZONE | Asia/Kolkata |

After backing up an existing database and verifying the target, use:

```cmd
python -m flask --app run.py db upgrade
python -m flask --app run.py db current
python -m flask --app run.py db check
```

At the backend repair checkpoint the migration head is `9b46d89854a5` (inventory stock table).

## 3. Start the application

For normal local use:

```cmd
set "DB_NAME="
python run.py
```

Default application URL: `http://127.0.0.1:5000`.

For Postman and acceptance testing, use the **separate test database** and port 5002, following the testing guide. Do not run mutation requests on the main database. Verify the effective database even if DB_NAME was set, because DATABASE_URL may override it.

All paths below are relative to the server URL. Use `Content-Type: application/json` for JSON requests and Postman's multipart file option for CSV. The examples use the synthetic test pair ML-SKU001 / ML-STORE001 unless noted; they are not production inventory.

## 4. Endpoint index

| Method | Path (prefix /api/v1) | Purpose |
|---|---|---|
| POST | /sales/import | Import daily sales CSV |
| POST | /forecasts/runs | Queue forecasting |
| GET | /forecasts/runs/{run_id} | Poll execution state |
| GET | /forecasts | Retrieve weekly forecasts |
| GET | /accuracy | Category model evaluation |
| GET | /recommendations | Filter recommendations |
| POST | /recommendations/generate | Calculate and save recommendation |
| POST | /recommendations/{rec_id}/decision | Approve/reject pending recommendation |
| PUT | /inventory | Create/update inventory position |
| GET | /inventory | Read inventory positions |
| GET | /skus | Active product lookup |
| GET | /stores | Store lookup |
| GET | /categories | Category lookup |
| GET | /dashboard/summary | Dashboard counts and latest run |

### 4.1 Import sales

`POST /api/v1/sales/import`

Multipart form-data with key `file` of type File. UTF-8 CSV, exact header order:

```csv
sku_id,store_id,sale_date,units,net_sales
TEST001,TESTS001,2026-12-01,20,1000
TEST001,TESTS001,2026-12-02,25,1250
```

IDs must exist, dates must be valid, units must be non-negative integers and net_sales must be finite, non-negative and fit the database precision. A successful upload upserts daily totals for each SKU/store/date and reaggregates affected Monday-start weeks. Treat each uploaded day's rows as the complete total for that day, not incremental transactions. Repeating the same file does not double totals.

HTTP 200 example:

```json
{"rows_loaded":2,"rows_rejected":0,"reasons":[]}
```

Rows loaded count input rows, not distinct days or weeks. All-invalid files can return 200 with zero loaded and rejection reasons. Mixed valid/invalid rows return 400 and do not partially save the batch. Invalid headers, malformed CSV, incorrect encoding or missing file also return 400. Legacy weekly data without matching daily detail can require all seven daily dates for the affected week (409), to avoid silently replacing historical totals. Database save failures can return 500. Do not assume a 200 means every row was accepted; inspect counters.

### 4.2 Start forecast run

`POST /api/v1/forecasts/runs`

```json
{"horizon_weeks":8}
```

HTTP 202:

```json
{"run_id":"generated-uuid","status":"queued"}
```

The configured horizon is eight weeks. A nonempty JSON object without horizon uses the default. Unsupported horizons or missing sales history return 400; another queued/running forecast returns 409. Generation runs asynchronously within the Flask process. Do not stop the server before it completes.

The pipeline generates lag, rolling, week-of-year, promotion and holiday features, compares baseline and LightGBM on historical holdout data, and uses the selected model with baseline fallback. Insufficient-history series use provisional forecasts as applicable. Model artifacts and evaluation metadata are local and database-scoped; they are generated, not source-controlled.

### 4.3 Poll forecast run

`GET /api/v1/forecasts/runs/{run_id}`

HTTP 200 (illustrative):

```json
{"run_id":"generated-uuid","status":"completed","horizon_weeks":8,"forecast_count":400}
```

States: queued, running, completed, failed. Poll every few seconds until completed or failed; unknown run returns 404. The count depends on available SKU/store history. On failure, inspect server logs instead of proceeding with a new recommendation. A successful 202 alone does not indicate that forecasts exist.

### 4.4 Get forecasts

`GET /api/v1/forecasts?sku_id=ML-SKU001&store_id=ML-STORE001`

| Query parameter | Meaning |
|---|---|
| sku_id, store_id | Required existing master IDs |
| model | Optional baseline or lightgbm |
| provisional | Optional true or false |

Returns weekly forecast records from the latest completed run for the pair, filtered when requested. HTTP 200 example:

```json
[
  {"week_start":"2027-01-04","model":"lightgbm","units":61.97,"provisional":false}
]
```

An empty array is a normal response when there are no matching records. Invalid/missing parameters return 400; unknown SKU/store return 404. The model filter does not generate a second forecast for comparison.

### 4.5 Accuracy

`GET /api/v1/accuracy?category=Grocery`

Example observed in the synthetic test database after a completed run:

```json
{
  "category":"Grocery",
  "holdout_weeks":8,
  "records_evaluated":160,
  "baseline_wape":5.4,
  "model_wape":3.4,
  "accepted":true,
  "selected_model":"lightgbm",
  "run_id":"164d58f0-ac22-43a6-a107-8ed7b4420b02"
}
```

WAPE (Weighted Absolute Percentage Error) = sum of absolute forecast errors divided by total actual sales, multiplied by 100. Lower is better; zero actual total makes the metric undefined. Acceptance compares model and baseline using the implemented model-selection rule. An unavailable model evaluation may produce null model_wape and accepted, with baseline fallback; null does not mean zero error or a rejected model. Use the exact category name from the lookup endpoint and check run_id. Missing category/unusable evaluation may return 400; unknown category or no completed run may return 404. Older runs without saved evaluation metadata may not report the original model comparison.

### 4.6 List recommendations

`GET /api/v1/recommendations?status=all&sku_id=ML-SKU001&store_id=ML-STORE001`

Optional filters: status (pending by default; also approved, rejected, auto_approved, all), sku_id, store_id and search (IDs/names). Invalid status returns 400. Empty list is valid.

HTTP 200 example:

```json
[
  {
    "rec_id":"generated-uuid",
    "sku_id":"ML-SKU001",
    "store_id":"ML-STORE001",
    "order_qty":528,
    "order_value":52800.0,
    "status":"pending",
    "drivers":["Forecast demand and stock position require replenishment"]
  }
]
```

Values and driver text are illustrative.

### 4.7 Generate recommendation

`POST /api/v1/recommendations/generate`

```json
{"sku_id":"ML-SKU001","store_id":"ML-STORE001","on_hand":0,"on_order":0}
```

The caller supplies stock counts, not forecast demand or sigma. Both counts must be non-negative whole numbers. The service reads the latest suitable eight-week forecast and daily sales history (56 days), then calculates demand variability, safety stock, reorder point, stock position and order quantity. Case-pack and MOQ are applied. Discontinued SKUs cannot receive recommendations.

HTTP 201 example (observed test values, identifiers omitted):

```json
{
  "rec_id":"generated-uuid",
  "sku_id":"ML-SKU001",
  "store_id":"ML-STORE001",
  "forecast_run_id":"generated-run-uuid",
  "forecast_units_next_8w":513.33,
  "sigma_daily":2.61,
  "daily_demand":9.17,
  "safety_stock":11.4,
  "reorder_point":75.57,
  "order_qty":528,
  "order_value":52800.0,
  "status":"pending",
  "drivers":[
    "Expected demand is 513.33 units over the next 8 weeks (9.17 units per day)",
    "Safety stock of 11.40 units is required to handle demand variability",
    "Stock position of 0 units is below the reorder point of 75.57 units"
  ]
}
```

Order value up to and including the approval threshold is auto_approved; above it is pending. HTTP 200 with `{"message":"Replenishment is not required"}` means no order was generated. Invalid input, discontinued SKU or missing required history can return 400; unknown master IDs return 404. Repeating a manual generation may create another recommendation; do not treat it as idempotent.

### 4.8 Decide recommendation

`POST /api/v1/recommendations/{rec_id}/decision`

Approve: `{"decision":"approve"}`

Reject: `{"decision":"reject","reason":"Insufficient budget"}`

HTTP 200: `{"status":"approved"}` or `{"status":"rejected"}`.

Only pending records can be decided. Invalid decision or missing rejection reason returns 400, unknown ID 404, already decided 409. A manual decision updates status and records approval history. Use a new pending ID for each successful decision test.

### 4.9 Inventory

`PUT /api/v1/inventory`

```json
{"sku_id":"ML-SKU001","store_id":"ML-STORE001","on_hand":10,"on_order":0}
```

HTTP 200 returns the saved SKU/store and stock values. Stock must be non-negative whole numbers; invalid input returns 400, unknown SKU/store 404. This replaces the pair's stock position; it is not a stock movement or order-fulfilment endpoint.

`GET /api/v1/inventory` returns HTTP 200 array, e.g.:

```json
[
  {"sku_id":"ML-SKU001","store_id":"ML-STORE001","on_hand":10,"on_order":0,"updated_at":"2026-12-28T20:57:50"}
]
```

### 4.10 Master data lookups

- `GET /api/v1/skus` — active SKUs. Optional category and search filters. Fields: sku_id, product_name, category, case_pack, moq, lead_time_days, unit_cost.
- `GET /api/v1/stores` — stores, with optional search, region and format filters. Fields: store_id, store_name, format, region.
- `GET /api/v1/categories` — array of category names (e.g. ["Electronics","Grocery","Personal Care"]).

These return 200 arrays. They provide dropdown/filter data to Sprint 3 pages; they do not create or modify masters.

### 4.11 Dashboard

`GET /api/v1/dashboard/summary` returns HTTP 200. Fields:

- total_skus, active_skus, total_stores
- total_daily_sales, total_weekly_sales (record counts)
- total_forecast_runs, completed_forecast_runs, latest_forecast_count
- latest_forecast_run (run_id, created_at, horizon_weeks, status, or null)
- total_recommendations, pending_recommendations, approved_recommendations, rejected_recommendations, auto_approved_recommendations

Counts describe the connected database, not a fixed demo result.

## 5. Scheduler

The scheduler is a separate process, not automatically running just because the web server is running.

```cmd
python run_scheduler.py
```

Configured schedule: forecasting/model retraining Sundays at 02:00, replenishment daily at 06:00, Asia/Kolkata by default. One-shot execution is supported with `python run_scheduler.py --job forecast` or `python run_scheduler.py --job replenishment`. The daily job uses stored inventory and skips existing recommendations according to its duplicate-prevention rule. Stop the process with Ctrl+C. Verify the database before starting; avoid multiple scheduler processes. A local in-process scheduler is not a durable distributed job queue.

## 6. Database and code map

| Table | Purpose |
|---|---|
| sku, store | Product and store masters |
| sales_daily, sales_weekly | Daily facts and weekly aggregates |
| sales_features | Lag/rolling/calendar features |
| promotion, holiday | Calendar and promotion data |
| forecast_run, forecast | Forecast execution and predictions |
| replenishment_rec, approval | Recommendations and decisions |
| inventory_stock | Current stock position |
| alembic_version | Migration tracking |

| Source | Responsibility |
|---|---|
| app/api/sales_routes.py, app/ingest/importer.py | CSV import |
| app/api/forecast_routes.py | Forecast, accuracy, recommendations and decisions |
| app/forecasting/pipeline.py, ml_model.py, baseline.py | Forecast generation and model selection |
| app/features/feature_generator.py, app/accuracy/wape.py | Features and accuracy |
| app/services/inventory.py, replenishment.py | Replenishment business rules |
| app/explanations/drivers.py | Explanation text |
| app/api/inventory_routes.py | Stock API |
| app/api/master_routes.py, dashboard_routes.py | Frontend data APIs |
| app/scheduler/ | Automatic jobs |
| app/models/, migrations/ | Database schema and evolution |

## 7. Testing

See the Postman testing guide in the postman directory for the isolated setup, request order and CSV prerequisites. The updated collection contains 87 requests across eight folders. The existing filename is retained to avoid breaking repository references.

Last reported automated regression: 61 pytest tests passed on replenishment_schema_test. A separate intentional test confirmed acceptance tests refuse the main database. The updated Postman collection has been prepared from the backend contract; its full HTTP execution has not yet been verified.

The application is currently a local development system. Do not expose its APIs publicly without authentication, authorization and production deployment safeguards.
