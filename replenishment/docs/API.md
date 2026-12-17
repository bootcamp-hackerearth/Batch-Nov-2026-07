# Sprint 2 - API Documentation

## Project Information

- Project: Demand Forecasting & Replenishment
- Team: POD 07
- Domain: Supermarket
- Sprint: 2
- Framework: Flask
- Database: MySQL
- ORM: Flask-SQLAlchemy
- API Version: v1

## Base URL

http://127.0.0.1:5000

## Start the Application

```powershell
python -m flask --app run run --debug
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Application status |
| POST | /api/v1/sales/import | Import sales CSV |
| POST | /api/v1/forecasts/runs | Queue a forecast run |
| GET | /api/v1/forecasts | Retrieve forecasts |
| GET | /api/v1/accuracy | Retrieve forecast accuracy |
| GET | /api/v1/recommendations | List recommendations |
| POST | /api/v1/recommendations/{rec_id}/decision | Approve or reject recommendation |

## 1. Application Status

Method: GET

Endpoint: /

Expected status: 200 OK

Checks whether the Flask application is running.

## 2. Sales Import

Method: POST

Endpoint: /api/v1/sales/import

Body type: multipart/form-data

File key: file

Required CSV header:

```csv
sku_id,store_id,sale_date,units,net_sales
```

Sample CSV:

```csv
sku_id,store_id,sale_date,units,net_sales
P001,S001,2026-11-23,20,1200
P001,S001,2026-11-24,25,1500
```

Response fields:

- rows_loaded
- rows_rejected
- reasons

Status codes:

- 200: Import processed
- 400: Invalid file or CSV header

Negative sales units are rejected.

Valid sales records are aggregated into weekly sales.

## 3. Start Forecast Run

Method: POST

Endpoint: /api/v1/forecasts/runs

Content-Type: application/json

Request body:

```json
{
    "horizon_weeks": 8
}
```

Sample response:

```json
{
    "run_id": "<generated-run-id>",
    "status": "queued"
}
```

Status codes:

- 202: Forecast run accepted
- 400: Invalid request or forecast horizon
- 409: Forecast run already in progress

Process the queued forecast run using:

```powershell
python -m scripts.process_forecast
```

## 4. Retrieve Forecasts

Method: GET

Endpoint:

/api/v1/forecasts?sku_id=P001&store_id=S001

Response fields:

- week_start
- model
- units
- provisional

Status codes:

- 200: Forecasts retrieved
- 400: Missing required parameters
- 404: Unknown SKU or store

An empty list may be returned when no forecasts
are available for a valid SKU and store.

## 5. Forecast Accuracy

Method: GET

Endpoint:

/api/v1/accuracy?category=Grocery

Response fields when sufficient data is available:

- baseline_wape
- model_wape
- accepted

Status codes:

- 200: Accuracy information available
- 404: No completed run or insufficient holdout data

WAPE measures forecast error relative to actual demand.

### Successful Accuracy Report

Request:

GET /api/v1/accuracy?category=Snacks

Expected status: 200 OK

Example response:

```json
{
    "baseline_wape": 20.0,
    "model_wape": 10.0,
    "accepted": true
}
```

The example uses synthetic holdout forecast records
provided by sql/demo_seed.sql.

WAPE is reported to one decimal place. Model acceptance
is determined using the unrounded WAPE values.

## 6. Replenishment Recommendations

Method: GET

Endpoint:

/api/v1/recommendations?status=pending

Supported statuses:

- pending
- approved
- rejected
- auto_approved

Status codes:

- 200: Recommendations retrieved
- 400: Invalid recommendation status

An empty list is valid when no recommendations match the requested status.

## 7. Recommendation Decision

Method: POST

Endpoint:

/api/v1/recommendations/{rec_id}/decision

Approval request:

```json
{
    "decision": "approve"
}
```

Rejection request:

```json
{
    "decision": "reject",
    "reason": "Sufficient stock is available"
}
```

Status codes:

- 200: Decision recorded
- 400: Invalid decision or missing rejection reason
- 404: Recommendation not found
- 409: Recommendation is not pending

## HTTP Status Codes

| Code | Meaning |
|---|---|
| 200 | OK |
| 202 | Accepted |
| 400 | Bad Request |
| 404 | Not Found |
| 405 | Method Not Allowed |
| 409 | Conflict |
| 500 | Internal Server Error |

## API Validation

The application uses:

- JSON request validation
- CSV header validation
- Database constraints
- Centralized JSON error handling
- CORS configuration
- Transaction handling

## Postman Testing

Collection:

postman/Sprint2_API.postman_collection.json

Import the collection into Postman.

Use the configured local Flask base URL.

Ensure the required sample records and CSV files are available before running the collection.

Some requests modify database records. Use a dedicated test database for repeated runs.

## Test Results

- Pytest: 47 passed
- Postman requests: 35
- Postman assertions: 81 passed
- Failed assertions: 0
- Repeatable API testing: Verified

The dedicated Postman test database can be restored using scripts/reset_postman.py.


## Database Migrations

Migration revision: 44ed13513980

Check migration status:

```powershell
python -m flask --app run db current
python -m flask --app run db check
```

## Security

- Database credentials are stored in .env.
- The .env file is excluded from Git.
- CORS origins are configured through environment variables.
- Invalid API requests return structured JSON errors.

## Project Scope

Sprint 2 focuses on Flask API development, MySQL database operations, SQLAlchemy ORM, database migrations and API testing.

The frontend is outside the current sprint scope.