# Demand Forecasting & Replenishment – Sprint 2

## 1. Overview

Sprint 2 focuses on developing the backend infrastructure for the Demand Forecasting & Replenishment System.

The application uses Flask to expose REST APIs, Flask-SQLAlchemy for database operations, MySQL for data storage and Flask-Migrate for database schema migrations.

The main functionalities include:

- SKU, Store and Sales data management.
- Sales data import through CSV files.
- Forecast run management and forecast retrieval.
- Forecast accuracy reporting.
- Replenishment recommendation management.
- Recommendation approval and rejection workflow.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Flask | REST API development |
| Flask-SQLAlchemy | ORM and database operations |
| MySQL | Relational database |
| Flask-Migrate | Database migrations |
| Alembic | Migration management |
| pytest | Automated testing |
| Postman | API testing |
| Git & GitHub | Version control |

## 3. Project Structure

```text
replenishment/
  app/{api,db,services}/
  data/sample/
  migrations/
  postman/
  scripts/seed.py
  sql/
  tests/{acceptance/,test_*.py}
```

## 4. Prerequisites

Install the following before setting up the application:

- Python 3.10 or later
- MySQL Server
- MySQL Client
- Git
- Postman

## 5. Installation and Setup

### Step 1: Clone the repository

```bash
git clone https://github.com/bootcamp-hackerearth/Batch-Nov-2026-07.git
```

Navigate to the project directory:

```bash
cd Batch-Nov-2026-07/replenishment
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Configure the database connection:

```env
DATABASE_URL=mysql+pymysql://username:password@localhost:3306/replen

TEST_DATABASE_URL=mysql+pymysql://username:password@localhost:3306/replen_test

SECRET_KEY=a-long-random-value
```

Replace the username and password with your MySQL credentials.

**Important:** Do not commit the `.env` file because it contains database credentials.

### Step 5: Database migrations

Apply the existing database migrations:

```bash
flask --app app db upgrade
```

Check the current migration:

```bash
flask --app app db current
```

Check whether the database schema matches the application models:

```bash
flask --app app db check
```

Then add the sample SKU and store:

```bash
python -m scripts.seed
```

For the full sample data set:

```bash
python -m scripts.make_sample
python -m scripts.load_sample
```

Baseline notes: the level ratio uses the last 4 known weeks (1.0 without a year-earlier match), and products with under a year of history use their 4-week average.

## 6. Running the Application

Start the Flask development server:

```bash
flask --app app run
```

The application will be available at:

```text
http://127.0.0.1:5000
```

All API endpoints use the following base URL:

```text
http://127.0.0.1:5000/api/v1
```

## 7. API Documentation

### 7.1 Sales Import API

**Endpoint:**

```http
POST /api/v1/sales/import
```

**Description:**

Imports historical sales data from a CSV file.

**Request format:**

Multipart form-data.

| Key | Type | Description |
|---|---|---|
| file | File | CSV file containing sales records |

**Required CSV columns:**

```csv
sku_id,store_id,sale_date,units,net_sales
```

**Sample CSV:**

```csv
sku_id,store_id,sale_date,units,net_sales
SKU001,STORE_TEST,2026-12-01,10,2500.00
SKU001,STORE_TEST,2026-12-02,12,3000.00
SKU001,STORE_TEST,2026-12-03,8,2000.00
```

**Successful response:**

HTTP `200 OK`

```json
{
    "rows_loaded": 3,
    "rows_rejected": 0,
    "reasons": []
}
```

**Possible error responses:**

- `400 Bad Request` – Missing CSV file, invalid file selection or invalid import data.

### 7.2 Start Forecast Run API

**Endpoint:**

```http
POST /api/v1/forecasts/runs
```

**Description:**

Creates a forecast run request for the specified forecasting horizon.

**Request body:**

```json
{
    "horizon_weeks": 8
}
```

**Successful response:**

HTTP `202 Accepted`

```json
{
    "run_id": "22092ea6-f023-4128-926b-897714098d74",
    "status": "queued"
}
```

**Possible error responses:**

- `400 Bad Request` – Missing or invalid forecasting horizon.
- `409 Conflict` – Another forecast run is already active.

### 7.3 Get Forecasts API

**Endpoint:**

```http
GET /api/v1/forecasts
```

**Description:**

Retrieves forecast records with optional SKU and store filters.

**Query parameters:**

| Parameter | Required | Description |
|---|---|---|
| sku_id | No | Filter forecasts by SKU |
| store_id | No | Filter forecasts by store |

**Example request:**

```http
GET /api/v1/forecasts?sku_id=SKU001&store_id=STORE_TEST
```

**Successful response:**

HTTP `200 OK`

Returns a JSON array containing forecast records.

Example structure:

```json
[
    {
        "week_start": "2026-12-07",
        "model": "baseline",
        "units": 15.0,
        "provisional": false
    }
]
```

**Possible error responses:**

- `404 Not Found` – Unknown SKU or store.

### 7.4 Get Accuracy API

**Endpoint:**

```http
GET /api/v1/accuracy
```

**Description:**

Retrieves forecast accuracy information using Weighted Absolute Percentage Error (WAPE).

**Query parameters:**

| Parameter | Required | Description |
|---|---|---|
| category | No | Filter accuracy results by product category |

**Example request:**

```http
GET /api/v1/accuracy?category=Food
```

**Successful response:**

HTTP `200 OK`

With `category`, returns `{baseline_wape, model_wape, accepted}`. Without it, returns a list by category.

**Possible error responses:**

- `404 Not Found` – No forecast run is available.

### 7.5 Get Recommendations API

**Endpoint:**

```http
GET /api/v1/recommendations
```

**Description:**

Retrieves replenishment recommendations based on their approval status.

**Query parameters:**

| Parameter | Required | Description |
|---|---|---|
| status | No | Filter by recommendation status. Defaults to `pending`. |

Supported statuses:

- pending
- approved
- rejected
- auto_approved

**Example request:**

```http
GET /api/v1/recommendations?status=pending
```

**Successful response:**

HTTP `200 OK`

Returns a JSON array containing recommendation details.

Example structure:

```json
[
    {
        "rec_id": "recommendation-id",
        "sku_id": "SKU001",
        "store_id": "STORE_TEST",
        "order_qty": 24,
        "order_value": 12000.00,
        "drivers": ["Forecast next 8 weeks: 412 units"],
        "status": "pending"
    }
]
```

**Possible error responses:**

- `400 Bad Request` – Invalid recommendation status.

### 7.6 Decide Recommendation API

**Endpoint:**

```http
POST /api/v1/recommendations/{rec_id}/decision
```

**Description:**

Allows an authorized approver to approve or reject a pending replenishment recommendation.

The approver is the logged-in category manager.

**Request body – Approval:**

```json
{
    "approver": "manager@example.com",
    "decision": "approve"
}
```

**Request body – Rejection:**

```json
{
    "approver": "manager@example.com",
    "decision": "reject",
    "reason": "Insufficient budget"
}
```

**Successful response:**

HTTP `200 OK`

```json
{
    "message": "Recommendation decision recorded",
    "rec_id": "recommendation-id",
    "status": "approved"
}
```

**Possible error responses:**

| HTTP Status | Description |
|---|---|
| 400 | Invalid decision or rejection without a reason |
| 404 | Recommendation not found |
| 409 | Recommendation has already been decided |

## 8. Testing

The project uses pytest for automated testing.

Run all tests from the `replenishment` directory:

```bash
pytest -v
```

The test suite covers:

- Database models and constraints.
- Sales import validation.
- Safety stock calculations.
- Replenishment quantity calculations.
- Automatic approval thresholds.
- Forecast accuracy calculations.
- Provisional forecast generation.
- Recommendation approval and rejection rules.

## 9. Postman API Testing

A Postman collection is available at:

```text
postman/Demand_Forecasting_Replenishment.postman_collection.json
```

### Importing the collection

1. Open Postman.
2. Select **Import**.
3. Choose the Postman collection JSON file.
4. Import the collection.
5. Expand the Demand Forecasting & Replenishment API collection.

### Testing the APIs

1. Start the Flask application.
2. Open the required API request in Postman.
3. Verify the request URL and HTTP method.
4. Provide the required query parameters or request body.
5. For Sales Import, attach the CSV file using form-data.
6. Click **Send**.
7. Verify the HTTP status code and response body.

## 10. Important Business Rules

- Negative sales units are rejected during import.
- Safety stock is calculated using demand variability and supplier lead time.
- Replenishment quantities follow MOQ and case-pack constraints.
- Recommendations with an order value up to ₹50,000 are automatically approved.
- Recommendations above ₹50,000 require approval.
- Recommendations cannot be modified after approval or rejection.
- Forecasts with fewer than eight weeks of sales history are treated as provisional.

## 11. Current Implementation Notes

- Forecast runs execute within the request. LightGBM is used for a category only when its holdout WAPE beats the baseline; model files are saved in `models_store/`.
- Each run also creates recommendations: pending ones are replaced, and a SKU-store with an approved order still within lead time is skipped. Stock levels come from the `inventory` table. Scheduled jobs run with `python -m app.jobs.scheduler` (Sunday 02:00 IST forecast, daily 06:00 recommendations) and log to `logs/jobs.log`. Upload the returns file to the import endpoint with form field `returns=true`; returns are stored separately and do not reduce demand history.
- Forecast retrieval and accuracy APIs return records available in the database.
- The application uses MySQL as its relational database.

## 12. Conclusion

Sprint 2 establishes the backend foundation for the Demand Forecasting & Replenishment System.

It provides database models, REST APIs, sales data ingestion, forecast management, replenishment recommendations, approval workflows, database migrations and automated testing.

These components provide the foundation for further development of the forecasting and inventory replenishment workflow.

## Login, dashboard and documents

Create users with `python -m scripts.create_user <id> <planner|category_manager>`. Log in with `POST /api/v1/auth/login` (`user_id`, `password`) and send `Authorization: Bearer <token>`. The web pages start at `/dashboard`. See `docs/RUNBOOK.md` and `docs/TRACEABILITY.md`.

## Design decisions

- Granularity: SKU-store-week forecasts, with one model per category to reduce data sparsity.
- Recommendation timing: with each forecast run and daily at 06:00 IST.
- New products: 80% of the category average, marked provisional.

## Accuracy on the sample data (8-week holdout, WAPE)

| Category | Baseline | LightGBM | In use |
|---|---|---|---|
| Food | 6.2% | 6.3% | Baseline |
| Beverages | 14.7% | 7.8% | LightGBM |
| Home | 12.0% | 15.0% | Baseline |

## Data assumptions and known limits

- Sample data is synthetic (seed 42). Import complete weeks only.
- Promotion uplift affects categories that use LightGBM only.
- Returns are stored but do not reduce demand.
- Automatic approval records a status; no purchase order is sent.
