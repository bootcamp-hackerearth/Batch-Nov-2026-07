# Demand Forecasting & Replenishment System

## Project Information

| Particulars         | Details                            |
| ------------------- | ---------------------------------- |
| Capstone Project    | RET-CP-01                          |
| Project Name        | Demand Forecasting & Replenishment |
| Batch               | Nov-2026-07                        |
| Team                | POD 07                             |
| Domain / Sub-Domain | Retail / Supply Chain & Logistics  |
| Process Area        | Inventory & Fulfilment             |

## Project Overview

The Demand Forecasting & Replenishment System is designed to improve inventory management in the retail industry. It analyzes historical sales data, generates demand forecasts using statistical forecasting techniques, and supports replenishment recommendations.

The system helps retailers maintain sufficient stock, reduce excess inventory and improve product availability across multiple stores.

## Problem Statement

Traditional replenishment systems depend on fixed minimum stock levels and historical sales averages. These methods may not effectively consider changing customer demand, promotions and seasonal variations.

As a result, popular products may run out of stock, while slow-moving products occupy unnecessary storage space and increase inventory costs.

## Project Objectives

- Forecast product demand at SKU and store levels.
- Analyze historical sales and demand patterns.
- Consider promotions and seasonal demand changes.
- Reduce stock-outs and excess inventory.
- Calculate safety stock and reorder quantities.
- Generate replenishment recommendations.
- Support order approval workflows.
- Measure forecast accuracy.
- Provide understandable explanations for replenishment recommendations.

## Project Scope

- Historical sales data import and validation.
- Statistical baseline demand forecasting.
- Sales feature generation, including lag, rolling average, promotion and holiday features.
- Inventory and stock-level calculations.
- Safety stock and reorder point calculation.
- Replenishment quantity recommendations.
- Supplier lead time, case-pack and Minimum Order Quantity (MOQ) considerations.
- Automatic and manual recommendation approval.
- Approval decision tracking.
- Forecast accuracy measurement using WAPE.
- REST API development and testing.

**Implementation Note:** The current implementation uses statistical baseline forecasting. Machine-learning forecasting is not included in the current scope.

## Proposed System Workflow

1. Collect historical sales data.
2. Validate and import sales records.
3. Generate relevant sales features.
4. Calculate baseline demand forecasts.
5. Consider inventory availability and safety stock.
6. Calculate replenishment quantities.
7. Validate supplier constraints such as lead time, case pack and MOQ.
8. Generate replenishment recommendations.
9. Apply the approval workflow.
10. Track approval decisions and forecast accuracy.

## Technology Stack

| Technology       | Purpose                                    |
| ---------------- | ------------------------------------------ |
| Python 3.10      | Application development and business logic |
| Flask 2.3.3      | REST API development                       |
| MySQL            | Relational database management             |
| Flask-SQLAlchemy | Database ORM                               |
| Flask-Migrate    | Database schema migrations                 |
| PyMySQL          | MySQL database connectivity                |
| pandas           | Sales data processing                      |
| pytest           | Automated testing                          |
| Postman          | API testing                                |
| Git & GitHub     | Version control and collaboration          |
| GitHub Projects  | Agile project management                   |

## Project Structure

```text
Batch-Nov-2026-07/
│
├── README.md
│
└── replenishment/
    ├── app/
    │   ├── accuracy/
    │   ├── api/
    │   ├── explanations/
    │   ├── features/
    │   ├── forecasting/
    │   ├── ingest/
    │   ├── models/
    │   ├── services/
    │   ├── config.py
    │   ├── extensions.py
    │   └── __init__.py
    │
    ├── migrations/
    ├── postman/
    │   ├── API_TESTING_GUIDE.md
    │   ├── Sprint_2_Replenishment_API_Testing.postman_collection.json
    │   └── postman_test_data/
    │
    ├── sql/
    ├── tests/
    │   ├── unit/
    │   └── acceptance/
    │
    ├── API_README.md
    ├── run.py
    └── test_connection.py
```

## API Endpoints

The application provides the following REST API endpoints:

| No. | Method | Endpoint                                    | Purpose                                |
| --- | ------ | ------------------------------------------- | -------------------------------------- |
| 1   | POST   | `/api/v1/sales/import`                      | Import sales data through CSV          |
| 2   | POST   | `/api/v1/forecasts/runs`                    | Create a forecast run                  |
| 3   | GET    | `/api/v1/forecasts`                         | Retrieve forecasts by SKU and store    |
| 4   | GET    | `/api/v1/accuracy`                          | Retrieve forecast accuracy             |
| 5   | GET    | `/api/v1/recommendations`                   | Retrieve replenishment recommendations |
| 6   | POST   | `/api/v1/recommendations/generate`          | Generate replenishment recommendations |
| 7   | POST   | `/api/v1/recommendations/{rec_id}/decision` | Approve or reject recommendations      |

For detailed request formats, parameters and response examples, refer to `replenishment/API_README.md`.

## Database

The application uses MySQL to store project data.

Main database tables include:

- `sku` – Product information.
- `store` – Store information.
- `sales_weekly` – Weekly sales records.
- `forecast` – Forecast results.
- `forecast_run` – Forecast execution tracking.
- `replenishment_rec` – Replenishment recommendations.
- `approval` – Approval decision history.
- `promotion` – Promotion information.
- `holiday` – Holiday information.
- `sales_features` – Generated sales features.


## Project Setup

### Prerequisites

- Python 3.10
- MySQL Server 8.x
- MySQL Command Line Client
- MySQL Workbench (optional)
- Visual Studio Code
- Postman
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/bootcamp-hackerearth/Batch-Nov-2026-07.git
cd Batch-Nov-2026-07
git checkout dhanush_pod7_sprint3
cd replenishment
```

### 2. Install Dependencies

```bash
python -m pip install Flask==2.3.3 Flask-SQLAlchemy==3.0.5 PyMySQL==1.2.4 python-dotenv Flask-Migrate pytest pandas
```

### 3. Create the Database

For a fresh installation, connect to MySQL:

```bash
mysql --default-character-set=utf8mb4 -u root -p
```

Create the database:

```sql
CREATE DATABASE replenishment_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_0900_ai_ci;
```

Select the database:

```sql
USE replenishment_db;
SELECT DATABASE();
```

If the database already exists and contains application tables,
do not recreate it or execute the initial schema scripts again.

### 4. Initialize the Database Schema

For a fresh, empty database, execute the following SQL scripts
from the MySQL client opened in the replenishment directory.

Execute the scripts in the specified order:

```sql
SOURCE sql/01_create_sku.sql;
SOURCE sql/02_create_store.sql;
SOURCE sql/03_create_sales_weekly.sql;
SOURCE sql/04_create_forecast.sql;
SOURCE sql/05_create_replenishment_rec.sql;
SOURCE sql/06_create_approval.sql;
SOURCE sql/07_create_forecast_run.sql;
SOURCE sql/08_add_forecast_run_fk.sql;
SOURCE sql/08_create_promotion.sql;
SOURCE sql/09_create_holiday.sql;
SOURCE sql/10_create_sales_features.sql;
```

Stop and resolve any errors before continuing.

Verify that all 10 application tables have been created:

```sql
SHOW TABLES;
```

Exit the MySQL client:

```sql
EXIT;
```

If the mysql command is not available in the system PATH,
use the full path to mysql.exe from the MySQL installation
directory.

### 5. Configure Environment Variables

Create a local .env file using the provided .env.example template.

For Windows CMD:

```cmd
copy .env.example .env
```

Update the .env file with your local database credentials
and a secure secret key.

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=replenishment_db

SECRET_KEY=your_secret_key

FORECAST_HORIZON_WEEKS=8
SERVICE_LEVEL_Z=1.65
APPROVAL_THRESHOLD_INR=50000
MIN_HISTORY_WEEKS=8
TIMEZONE=Asia/Kolkata
```

The application also supports DATABASE_URL as an optional
database connection override.

Do not commit the .env file or actual credentials to GitHub.

### 6. Verify Database Connectivity

Run the database connection test:

```bash
python test_connection.py
```

Verify that the application is connected to the intended database:

```bash
python -c "from app import create_app; from app.extensions import db; app=create_app(); app.app_context().push(); print('Connected database:', db.engine.url.database)"
```

### 7. Initialize Database Migration Tracking

The initial database schema is created using the SQL scripts.
The existing Alembic baseline migration represents that schema.

For a fresh database, after successfully creating and verifying
all application tables, register the baseline revision:

```bash
python -m flask --app app:create_app db stamp 2a0232e19995
```

Verify the current migration revision:

```bash
python -m flask --app app:create_app db current
```

Apply any subsequent migrations:

```bash
python -m flask --app app:create_app db upgrade
```

Check for differences between the database schema and ORM models:

```bash
python -m flask --app app:create_app db check
```

Expected result:

```text
No new upgrade operations detected.
```

For an existing database with migration tracking already
initialized, do not stamp the baseline again. Back up the
database before applying subsequent migrations.

### 8. Run the Application

From the replenishment directory:

```bash
python run.py
```

Application URL:

```text
http://127.0.0.1:5000
```

The application serves the web interface and REST API
through the Flask server.


## Testing

The project uses pytest for automated unit and acceptance testing.

Run the test suite from the `replenishment` directory:

```bash
python -m pytest -v
```

### Latest Test Results

| Particulars    |       Result |
| -------------- | -----------: |
| Total tests    |           23 |
| Passed         |           23 |
| Failed         |            0 |
| Execution time | 4.52 seconds |

All 23 tests passed successfully in the latest recorded test execution.

### Postman API Testing

The project includes a Postman collection containing API test scenarios and supporting CSV test data.

Files are available under:

```text
replenishment/postman/
```

- `Sprint_2_Replenishment_API_Testing.postman_collection.json`
- `API_TESTING_GUIDE.md`
- `postman_test_data/`

Refer to the API testing guide for instructions on importing and executing the collection.

## Agile and Version Control

The project follows Agile and Scrum practices to organize development activities and track progress.

- User stories and acceptance criteria.
- Sprint planning and task management.
- Individual Git branches.
- Git commits for tracking code changes.
- Pull requests for code review and collaboration.
- GitHub Projects for monitoring project progress.

## Expected Outcomes

- Improved demand planning.
- Reduced stock-outs and excess inventory.
- Better product availability.
- Improved inventory management.
- More consistent replenishment decisions.
- Better visibility into approval decisions.
- Improved supply chain efficiency.
## Replenishment Engine

The replenishment engine integrates stored forecasts, daily sales history, SKU information and current stock quantities to generate inventory recommendations.

### Implemented Features

- Automatic retrieval of the latest completed eight-week forecast.
- Daily demand variability calculation using 56 days of sales history.
- Safety stock and reorder point calculation.
- Minimum order quantity and case pack rounding.
- Automatic approval for order values up to INR 50,000.
- Manager approval for orders exceeding INR 50,000.
- Three human-readable recommendation drivers.
- Prevention of recommendations for discontinued SKUs.

### Database Migration

The database schema includes the following additions:

- `sales_daily` table for daily sales records.
- `is_discontinued` column in the `sku` table.

For an existing database managed by Flask-Migrate, apply the migration:

```cmd
python -m flask --app run.py db upgrade
```

Back up the database before applying migrations.

### Recommendation APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/recommendations/generate` | Generate recommendation |
| GET | `/api/v1/recommendations?status=pending` | List pending recommendations |
| POST | `/api/v1/recommendations/<rec_id>/decision` | Approve or reject recommendation |

Example recommendation request:

```json
{
    "sku_id": "SKU001",
    "store_id": "STORE001",
    "on_hand": 10,
    "on_order": 0
}
```

### Current Limitations

- Recommendation generation requires 56 complete days of daily sales history.
- Existing weekly sales records cannot reconstruct daily demand variability.
- Sales imports currently use weekly snapshot replacement semantics.
- Duplicate recommendation prevention is not yet implemented.

### Testing

Run the automated tests against the dedicated test database:

```cmd
set "DB_NAME=replenishment_schema_test" && python -m pytest tests -q
```

Verified result: 51 tests passed.
## Team Members – POD 07

- Dhanushwaran S
- Dhanushya M
- Aftab Muhammad
- Antony CJ
- Mohammed Shameem S

## GitHub Repository

[Batch-Nov-2026-07](https://github.com/bootcamp-hackerearth/Batch-Nov-2026-07)

## Conclusion

The Demand Forecasting & Replenishment System aims to improve traditional inventory management through data-driven demand analysis, statistical forecasting and replenishment recommendations.

By combining sales data processing, inventory calculations, approval workflows and API-based services, the system supports better replenishment decisions and helps retailers maintain product availability.

---

## Automated Forecasting and Replenishment

APScheduler is used to automate forecasting, model
retraining and replenishment recommendation generation.

### Schedule

| Job | Schedule (IST) |
| --- | --- |
| Forecast and model retraining | Sunday at 02:00 AM |
| Replenishment generation | Daily at 06:00 AM |

### Run the Application

Start the Flask application:

    python run.py

Start the scheduler in a separate terminal:

    python run_scheduler.py

### Manual Job Execution

    python run_scheduler.py --job forecast
    python run_scheduler.py --job replenishment

### Inventory API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| PUT | /api/v1/inventory | Update inventory stock |
| GET | /api/v1/inventory | Retrieve inventory records |

Example inventory update request:

    {
        "sku_id": "SKU001",
        "store_id": "STORE001",
        "on_hand": 10,
        "on_order": 0
    }

### Sales Import Improvements

- Incremental daily snapshot updates.
- Weekly sales recalculated from stored daily records.
- Repeated uploads do not double-count sales.
- Protection against historical weekly data loss.

### Scheduler Safeguards

- Checks sales and inventory availability.
- Skips discontinued SKUs.
- Checks forecast availability and freshness.
- Skips existing pending or approved recommendations.
- Logs generated, skipped and failed recommendations.

### Database Migration

    python -m flask --app run.py db upgrade

### Current Limitations

- Inventory must be supplied through the inventory API.
- Daily sales must be imported before replenishment runs.
- Sales availability does not guarantee import completion.
- Approved orders require future fulfilment tracking.
- Duplicate protection applies to scheduled generation.
- Only one scheduler process should be running.
- Forecast freshness rules may skip Sunday recommendations.
- Inventory timestamps assume the database uses local time.
- Missed jobs while the scheduler is offline are not recovered.

### Testing

    set "DB_NAME=replenishment_schema_test"
    python -m pytest tests -q

Result: 54 tests passed.


## Frontend API Support

The following REST APIs support Sprint 3 frontend
development using HTML, CSS, Bootstrap and JavaScript.

### Master Data and Dashboard APIs

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /api/v1/skus | Retrieve active products |
| GET | /api/v1/stores | Retrieve stores |
| GET | /api/v1/categories | Retrieve unique active categories |
| GET | /api/v1/dashboard/summary | Retrieve dashboard counts |

### Search and Filtering

| Endpoint | Query Parameters |
| --- | --- |
| /api/v1/skus | search, category |
| /api/v1/stores | search, region, format |
| /api/v1/forecasts | sku_id, store_id, model, provisional |
| /api/v1/accuracy | category |
| /api/v1/recommendations | status, sku_id, store_id, search |

### Example Requests

    GET /api/v1/skus?category=Grocery
    GET /api/v1/stores?region=South
    GET /api/v1/forecasts?sku_id=SKU001&store_id=STORE001&model=baseline
    GET /api/v1/recommendations?status=all&sku_id=SKU001

### API Behaviour

- SKU and store search supports IDs and names.
- Discontinued SKUs are excluded from master data results.
- Forecast retrieval requires SKU and store IDs.
- Forecast model filters support baseline and lightgbm.
- Provisional filters support true and false.
- Recommendation status defaults to pending.
- Use status=all to retrieve all recommendation statuses.
- Recommendation search supports IDs and product/store names.
- Multiple filters can be combined.
- Invalid model, provisional and status values return HTTP 400.
- Unmatched filters return an empty JSON list.
- Existing API response structures remain compatible.

### Dashboard

The dashboard summary includes SKU, store, sales record,
forecast run and recommendation counts.

The forecast count represents the latest completed run.

### Current Limitations

- Pagination is not implemented.
- Search debouncing will be implemented in frontend JavaScript.

### Testing

    set "DB_NAME=replenishment_schema_test"
    python -m pytest tests -q

Frontend API tests: 7 passed.
Full regression suite: 61 passed.


## Backend Readiness for Sprint 3

The Sprint 2 backend was reviewed and improved before continuing Sprint 3 frontend development.

### Completed Backend Improvements

- B01: Centralized configuration and database schema alignment.
- B02: Business calculations and input validation.
- B03: Sales CSV validation and daily/weekly aggregation.
- B04: Baseline forecast execution pipeline.
- B05: LightGBM forecasting and WAPE-based model selection.
- B06: Forecast-driven replenishment and approval workflow.
- B07: Automated forecasting and replenishment scheduling.
- B08: Master data, dashboard and frontend filtering APIs.
- B09: Test isolation, database safety and API documentation.

### Final Verification Results

| Verification | Result |
|---|---|
| Automated test suite | 61 passed |
| Independent recommendation tests | 2 passed |
| Test database safety guard | Passed |
| API smoke testing | 9/9 endpoints returned HTTP 200 |
| Database migration | 9b46d89854a5 (head) |
| Database schema consistency | No new upgrade operations detected |
| Postman collection | 87 requests across 8 folders |
| Postman JSON validation | Passed |
| Git whitespace validation | Passed |

### Running Automated Tests

Run the following commands from the replenishment directory using Windows CMD:

```cmd
set "DB_NAME=replenishment_schema_test"
python -m pytest tests -q
set "DB_NAME="
```

Acceptance tests must use the dedicated test database. The database safety guard checks the configured database name.

### Known Limitations

- Forecast execution uses an in-process background thread rather than a durable task queue.
- Scheduler execution requires a separately running scheduler process.
- Scheduling depends on timely sales imports, inventory updates and forecast availability.
- Replenishment requires complete daily sales history for the preceding 56 days relative to the forecast start.
- Manual recommendation generation does not guarantee duplicate prevention.
- Approved recommendations do not yet have a complete order fulfilment lifecycle.
- Authentication and role-based authorization are not yet implemented.
- API list endpoints do not currently support pagination.
- Machine-learning evaluation has been demonstrated using synthetic test data.
- Historical baseline-only accuracy results are not persisted for every forecast run.
- The updated Postman collection has been structurally validated, but all 87 requests have not been individually re-executed.

### Readiness Status

The backend is ready to support Sprint 3 frontend development in the local training environment.

The existing Flask application and REST APIs will be reused for HTML, CSS, Bootstrap and JavaScript integration.

Production deployment readiness is outside the scope of this verification.
**Developed by POD 07 | Batch November 2026 | UST Capstone Project**
