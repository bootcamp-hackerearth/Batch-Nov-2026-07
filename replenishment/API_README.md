# Demand Forecasting and Replenishment API

## 1. Project Overview

The Demand Forecasting and Replenishment application provides REST APIs for importing sales data, managing forecast runs, retrieving forecasts, checking forecast accuracy, retrieving replenishment recommendations, and managing approval decisions.

### Technology Stack

- **Programming Language:** Python 3.10
- **Backend Framework:** Flask
- **Database:** MySQL
- **ORM:** Flask-SQLAlchemy
- **Database Migration:** Flask-Migrate
- **Database Driver:** PyMySQL
- **API Testing:** Postman
- **Testing Framework:** Pytest

## 2. Project Setup

### Prerequisites

- Python 3.10
- MySQL Server
- VS Code
- Postman

### Install Dependencies

Open CMD inside the `replenishment` folder and install the required packages:

```bash
pip install Flask==2.3.3 Flask-SQLAlchemy==3.0.5 PyMySQL==1.2.4 python-dotenv Flask-Migrate pytest
```

### Database Configuration

Create a MySQL database:

```sql
CREATE DATABASE replenishment_db;
```

### Environment Variables

Create a `.env` file inside the `replenishment` folder.

Add your own database password and secret key:

```env
DB_PASSWORD=your_mysql_password
SECRET_KEY=your_secret_key
```

Do not share or commit the `.env` file.

## 3. Running the Application

Open CMD inside the `replenishment` folder.

Run:

```bash
python -m flask --app "app:create_app()" run --debug
```

The application runs at:

```text
http://127.0.0.1:5000
```

Keep the terminal running while testing APIs.

## 4. API Endpoints

Base URL:

```text
http://127.0.0.1:5000
```

### API 01 – Import Sales CSV

**Endpoint:**

`POST /api/v1/sales/import`

**Purpose:** Upload a CSV file containing sales records.

**Postman Configuration:**

- Method: POST
- Body: form-data
- Key: `file`
- Type: File
- Value: Select the CSV file.

**Required CSV Columns:**

| Column | Description |
|---|---|
| sku_id | Product ID |
| store_id | Store ID |
| sale_date | Sales date |
| units | Units sold |
| net_sales | Net sales amount |

**Example CSV:**

```csv
sku_id,store_id,sale_date,units,net_sales
TEST001,TESTS001,2026-12-01,20,1000
TEST001,TESTS001,2026-12-02,25,1250
TEST002,TESTS001,2026-12-03,30,900
```

**Successful Response – HTTP 200**

```json
{
    "reasons": [],
    "rows_loaded": 5,
    "rows_rejected": 0
}
```

The actual values depend on the uploaded CSV.

**Possible Error Responses:**

- HTTP 400 – CSV file missing, no file selected, or incorrect CSV headers.

### API 02 – Create Forecast Run

**Endpoint:**

`POST /api/v1/forecasts/runs`

**Purpose:** Create a new forecast run.

**Request Body:**

```json
{
    "horizon_weeks": 8
}
```

**Successful Response – HTTP 202**

```json
{
    "run_id": "generated-uuid",
    "status": "queued"
}
```

**Possible Error Responses:**

- HTTP 400 – Invalid forecast horizon.
- HTTP 409 – Another forecast run is already in progress.

**Note:** This endpoint currently creates a queued forecast run. The actual forecast execution process is not yet connected.

### API 03 – Get Forecasts

**Endpoint:**

`GET /api/v1/forecasts?sku_id=TEST001&store_id=TESTS001`

**Purpose:** Retrieve forecasts for a particular product and store.

**Query Parameters:**

| Parameter | Description |
|---|---|
| sku_id | Product ID |
| store_id | Store ID |

**Successful Response – HTTP 200**

```json
[]
```

An empty array means no forecast records are currently available for the requested product and store.

**Possible Error Responses:**

- HTTP 400 – Missing required query parameters.
- HTTP 404 – Unknown SKU or store.

### API 04 – Get Forecast Accuracy

**Endpoint:**

`GET /api/v1/accuracy?category=Grocery`

**Purpose:** Retrieve forecast accuracy information for a product category.

**Query Parameter:**

| Parameter | Description |
|---|---|
| category | Product category |

**Successful Response – HTTP 200**

```json
{
    "baseline_wape": 18.2,
    "model_wape": null,
    "accepted": false
}
```

This is an illustrative response structure, not a result from the current database.

**Possible Error Responses:**

- HTTP 400 – Missing category or unavailable accuracy calculation.
- HTTP 404 – No completed forecast run or no matching category.

**Note:** Machine-learning forecasting is not implemented. The current accuracy implementation reports baseline WAPE and does not calculate model WAPE.

### API 05 – Get Replenishment Recommendations

**Endpoint:**

`GET /api/v1/recommendations?status=pending`

**Purpose:** Retrieve replenishment recommendations based on their status.

**Query Parameter:**

| Parameter | Description |
|---|---|
| status | Recommendation status; defaults to pending |

Supported statuses:

- pending
- approved
- rejected
- auto_approved

**Successful Response – HTTP 200**

```json
[
    {
        "drivers": [],
        "order_qty": 600,
        "order_value": 30000.0,
        "rec_id": "TEST-REC-003",
        "sku_id": "TEST001",
        "store_id": "TESTS001"
    }
]
```

**Possible Error Response:**

- HTTP 400 – Unknown recommendation status.

### API 06 – Recommendation Decision

**Endpoint:**

`POST /api/v1/recommendations/{rec_id}/decision`

**Purpose:** Approve or reject a pending replenishment recommendation.

**Example URL:**

`POST /api/v1/recommendations/TEST-REC-003/decision`

**Request Body – Approve:**

```json
{
    "decision": "approve"
}
```

**Request Body – Reject:**

```json
{
    "decision": "reject",
    "reason": "Insufficient budget"
}
```

**Successful Response – HTTP 200**

```json
{
    "status": "approved"
}
```

**Possible Error Responses:**

- HTTP 400 – Invalid decision or rejection without a reason.
- HTTP 404 – Recommendation ID not found.
- HTTP 409 – Recommendation is not in pending status.

**Approval History:**

When a decision is made, the recommendation status is updated and an approval history record is created in the `approval` table.

## 5. Postman Testing

The following requests were configured and tested in Postman:

| No. | Request | Method |
|---|---|---|
| 01 | Import Sales CSV | POST |
| 02 | Create Forecast Run | POST |
| 03 | Get Forecasts | GET |
| 04 | Get Accuracy | GET |
| 05 | Get Recommendations | GET |
| 06 | Recommendation Decision | POST |

### Verified Results

- Sales CSV import successfully loaded 5 records with zero rejected records.
- Duplicate active forecast run was correctly prevented with HTTP 409.
- Forecast retrieval returned HTTP 200 with an empty result.
- Accuracy API correctly reported that no completed forecast run was available.
- Pending recommendation retrieval returned the expected recommendation.
- Recommendation approval successfully updated its status and created an approval history record.

## 6. Database Tables

The application uses the following main database tables:

| Table | Purpose |
|---|---|
| sku | Stores product information |
| store | Stores store information |
| sales_weekly | Stores weekly sales data |
| forecast | Stores forecast results |
| forecast_run | Tracks forecast execution status |
| replenishment_rec | Stores replenishment recommendations |
| approval | Maintains approval history |

## 7. Important Notes

- Database credentials and secret keys are maintained in `.env`.
- The `.env` file is excluded from Git using `.gitignore`.
- Flask-Migrate is configured for database migration management.
- Existing database schema has been registered as a baseline migration.
- The actual forecast-generation and complete replenishment-generation workflows are not yet integrated.
- Machine-learning forecasting is outside the current implementation scope.

## 8. Conclusion

The project provides Flask REST APIs for sales data import, forecast-run management, forecast retrieval, accuracy retrieval, replenishment recommendation retrieval, and recommendation approval decisions.

The implemented endpoints have been tested using Postman, and the recommendation approval process has also been verified in the MySQL database.
