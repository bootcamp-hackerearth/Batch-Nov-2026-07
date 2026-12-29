
# Demand Forecasting & Replenishment

## Project Information

| Field | Details |
|---|---|
| Project | Demand Forecasting & Replenishment |
| Domain | Retail - Supermarket |
| Team | POD 07 |
| Developer | Mohammed Shameem S |
| Sprint | Sprint 2 |
| Technology | Python, Flask, MySQL |
| Branch | mohammed-shameem-s-sprint2 |

## Overview

Demand Forecasting & Replenishment is a retail inventory management project designed to improve product availability and reduce excess inventory.

Sprint 1 implemented the core business logic using a Python CLI application. Sprint 2 extends the project into a Flask REST API with MySQL database integration, SQLAlchemy ORM, input validation, database migrations and automated testing.

## Problem Statement

Supermarkets face stock shortages and excess inventory due to inaccurate demand estimation and fixed replenishment methods.

The system uses historical sales information and replenishment rules to support better inventory planning and purchasing decisions.

## Objectives

- Import and validate historical sales data.
- Store and manage retail data using MySQL.
- Generate and retrieve demand forecasts.
- Support an eight-week forecasting horizon.
- Calculate replenishment requirements using business rules.
- Support recommendation approval and rejection.
- Provide REST API endpoints for application integration.
- Ensure reliability through automated testing.

## Sprint Progress

| Sprint | Scope | Status |
|---|---|---|
| Sprint 1 | Python CLI and business logic | Completed |
| Sprint 2 | Flask REST API and MySQL | Implemented |
| Sprint 3 | Frontend development | Upcoming |
| Sprint 4 | Application integration | Upcoming |

## Technology Stack

- Python
- Flask
- Flask-SQLAlchemy
- MySQL
- PyMySQL
- Flask-Migrate
- Alembic
- Flask-CORS
- python-dotenv
- pytest
- Postman
- Git and GitHub
- GitHub Projects

## System Architecture

```text
Postman / API Client
        |
        v
    Flask API
        |
        v
     Blueprints
        |
        v
Validation and Business Logic
        |
        v
  SQLAlchemy ORM
        |
        v
   MySQL Database
```

## Project Structure

```text
replenishment/
|
|-- app/
|   |-- api/
|   |-- db_models/
|   |-- accuracy/
|   |-- approval/
|   |-- forecasting/
|   |-- ingest/
|   |-- replenish/
|   |-- __init__.py
|   |-- config.py
|   |-- errors.py
|   |-- extensions.py
|
|-- migrations/
|-- scripts/
|-- sql/
|-- tests/
|   |-- unit/
|   |-- acceptance/
|   |-- conftest.py
|
|-- docs/
|   |-- API.md
|
|-- postman/
|   |-- Sprint2_API.postman_collection.json
|
|-- .env.example
|-- .gitignore
|-- requirements.txt
|-- run.py
|-- README.md
```

The structure above shows the main project components.

## Key Features

### Sales Management

- CSV sales data import.
- Required header validation.
- Negative sales unit rejection.
- Weekly sales aggregation.
- SKU and store validation.

### Forecast Management

- Eight-week forecast horizon.
- Forecast run creation and processing.
- Duplicate active run prevention.
- SKU and store-based forecast retrieval.
- Provisional forecasting for limited sales history.

### Replenishment Rules

- Daily demand calculation.
- Safety stock calculation.
- Reorder point calculation.
- Minimum order quantity handling.
- Case pack rounding.
- Order value calculation.
- Approval threshold validation.

### Approval Workflow

- Pending recommendations.
- Automatic approval based on order value.
- Manual approval and rejection.
- Mandatory rejection reason.
- Prevention of repeated decisions.

### API and Database

- REST API endpoints.
- Flask application factory.
- Blueprint-based architecture.
- Centralized JSON error handling.
- CORS configuration.
- SQLAlchemy models and relationships.
- Database constraints and transactions.
- Flask-Migrate database migrations.

## Database Schema

The application uses seven application tables.

| Table | Purpose |
|---|---|
| sku | Product information and replenishment parameters |
| store | Store information |
| sales_weekly | Aggregated weekly sales |
| forecast | Generated demand forecasts |
| forecast_run | Forecast execution tracking |
| replenishment_rec | Replenishment recommendations |
| approval | Approval and rejection records |

The alembic_version table is maintained by Flask-Migrate to track database revisions.

### Database Concepts Implemented

- Primary keys
- Composite primary keys
- Foreign keys
- Unique constraints
- Check constraints
- Table relationships
- DDL and DML operations
- Transactions
- COMMIT and ROLLBACK
- Aggregate functions
- GROUP BY and HAVING
- SQL joins
- Subqueries
- Correlated subqueries
- Common Table Expressions

## Business Rules

### Forecast Horizon

The forecast horizon is eight weeks.

### Provisional Forecast

When historical sales data is available for fewer than eight weeks:

```text
Provisional Demand = Category Average x 0.8
```

### Daily Demand

```text
Daily Demand = Eight-week Forecast / 56
```

### Safety Stock

```text
Safety Stock = 1.65 x Daily Demand Standard Deviation
               x Square Root of Lead Time
```

### Reorder Point

```text
Reorder Point = Daily Demand x Lead Time + Safety Stock
```

### Inventory Position

```text
Inventory Position = On-hand Stock + On-order Stock
```

### Replenishment Quantity

The replenishment business rule considers forecast demand, safety stock, inventory position, minimum order quantity and case pack size.

The final quantity is rounded upward to a valid case pack multiple.

### Order Value

```text
Order Value = Order Quantity x Unit Cost
```

### Approval Threshold

| Order Value | Status |
|---|---|
| Up to INR 50,000 | auto_approved |
| Above INR 50,000 | pending |

A rejected recommendation must contain a valid reason.

### Forecast Accuracy

Weighted Absolute Percentage Error (WAPE) is used to measure forecast accuracy.

```text
WAPE = SUM(Absolute Actual - Forecast Error)
       / SUM(Actual Demand) x 100
```

Accuracy evaluation requires sufficient actual and forecast data.

## Installation and Setup

### 1. Prerequisites

- Python
- MySQL Server
- MySQL Workbench
- Git
- Postman
- Visual Studio Code or another code editor

### 2. Clone the Repository

```powershell
git clone --branch mohammed-shameem-s-sprint2 https://github.com/bootcamp-hackerearth/Batch-Nov-2026-07.git

cd Batch-Nov-2026-07
cd replenishment
```

### 3. Create a Virtual Environment

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 5. Create the MySQL Database

Execute in MySQL Workbench:

```sql
CREATE DATABASE IF NOT EXISTS replenishment_db;
```

### 6. Configure Environment Variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Update the database credentials and other configuration values in .env.

The .env file must not be committed to GitHub.

### 7. Apply Database Migrations

For a newly created empty database:

```powershell
python -m flask --app run db upgrade
```

Verify the migration:

```powershell
python -m flask --app run db current
python -m flask --app run db check
```

Initial migration revision:

```text
44ed13513980
```

Do not downgrade an existing database containing important records.

### 8. Prepare Sample Data

Create the required SKU and store records before importing sales data.

Use the sample data and SQL resources provided in the project, where applicable.

### 9. Run the Application

```powershell
python -m flask --app run run --debug
```

Local application URL:

```text
http://127.0.0.1:5000
```

Debug mode is intended for local development only.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application status |
| POST | /api/v1/sales/import | Import sales CSV |
| POST | /api/v1/forecasts/runs | Start forecast run |
| GET | /api/v1/forecasts | Retrieve forecasts |
| GET | /api/v1/accuracy | Retrieve accuracy information |
| GET | /api/v1/recommendations | List recommendations |
| POST | /api/v1/recommendations/{rec_id}/decision | Approve or reject |

Detailed request formats, response fields and status codes are available in [API Documentation](docs/API.md).

## Forecast Execution

Create a forecast run using the following API request.

```text
POST /api/v1/forecasts/runs
```

Request body:

```json
{
    "horizon_weeks": 8
}
```

Process the queued forecast using:

```powershell
python -m scripts.process_forecast
```

Retrieve the generated forecasts:

```text
GET /api/v1/forecasts?sku_id=P001&store_id=S001
```

## Testing

### Automated Testing

Execute:

```powershell
python -m pytest -q
```

Verified result:

```text
47 passed
```

The automated test suite uses a temporary SQLite database to isolate test data from the main MySQL database.

### Postman Testing

Import the collection:

```text
postman/Sprint2_API.postman_collection.json
```

The collection covers:

- Application and error handling
- Sales import
- Forecast management
- Accuracy
- Recommendations
- Approval workflow

Prepare the required sample data and CSV files before running the collection.

Use a dedicated test database for repeated collection runs because some requests modify database records.

### Repeatable Postman Testing

A dedicated MySQL database, `replenishment_sprint2_postman`, is used for isolated API testing.

Before each collection execution, reset the demonstration data:

```powershell
python -m scripts.reset_postman
```

Start the application:

```powershell
python -m flask --app run run --debug
```

Run the complete Postman collection.

Repeatable testing has been successfully verified with 81 out of 81 assertions passing after each reset.

The reset script does not modify the main application database.

### Verified Test Results

| Testing Method | Passed | Failed |
|---|---:|---:|
| pytest | 47 | 0 |
| Postman | 81 | 0 |

The Postman count represents test assertions, not the number of API endpoints.

### Acceptance Tests

| Test ID | Scenario |
|---|---|
| T-01 | Negative sales units rejection |
| T-02 | Safety stock calculation |
| T-03 | Case pack rounding |
| T-04 | Automatic approval threshold |
| T-05 | Pending approval above threshold |
| T-06 | WAPE calculation |
| T-07 | Provisional forecast |
| T-08 | Rejection without reason |
| T-09 | Repeated approval prevention |

## Database Migration Verification

The initial database migration was verified using a separate MySQL database.

The verification covered:

- Database creation through migrations.
- Migration upgrade.
- Migration downgrade.
- Reapplication of migrations.
- Database constraint comparison.
- Schema consistency checks.
- Preservation of the original application database.

## Version Control and Agile Practice

Git and GitHub are used for source code management.

The project follows incremental development with meaningful commits, individual feature branches and GitHub Projects for task tracking.

Sprint 1 and Sprint 2 are maintained in separate branches.

| Sprint | Branch |
|---|---|
| Sprint 1 | mohammed-shameem-s |
| Sprint 2 | mohammed-shameem-s-sprint2 |

## Sprint 2 Demonstration Setup

A separate MySQL database named `replenishment_sprint2_demo` supports reproducible API testing and demonstration.

1. Create the demonstration database.
2. Set DB_NAME to replenishment_sprint2_demo.
3. Apply the existing database migration.
4. Execute sql/demo_seed.sql using MySQL Workbench.
5. Start the Flask API.
6. Import and execute the Postman collection.

The seed script provides sample products, stores, weekly sales, forecasts and replenishment recommendations.

Synthetic holdout forecast data is used to demonstrate WAPE calculation and the model acceptance rule.

Run the complete collection against fresh demonstration data because forecast and approval requests modify the database state.

## Project Limitations

- The current implementation is intended for training and demonstration.
- Forecast accuracy depends on the amount and quality of historical sales data.
- Forecast processing is triggered manually.
- Full production-level machine learning training and scheduled forecasting are not claimed as completed.
- Replenishment formulas and approval workflows are implemented, but production inventory integration requires further work.
- Frontend development is outside Sprint 2 scope.
- Production authentication and deployment require further development.
- The current forecast processor implements simple moving-average and provisional forecasts.
- The successful accuracy demonstration uses synthetic holdout predictions.
- Full seasonal forecasting, actual LightGBM training, automatic recommendation generation and scheduling require further implementation.
- CSV imports replace existing weekly aggregates for the corresponding SKU-store-week combinations.

## Future Enhancements

- Interactive frontend interface.
- Dashboard and inventory visualization.
- Improved forecasting models.
- Automated forecast scheduling.
- Live inventory integration.
- User authentication and authorization.
- Application deployment.

## Repository

https://github.com/bootcamp-hackerearth/Batch-Nov-2026-07

## Team - POD 07

- Mohammed Shameem S
- Dhanushwaran S
- Dhanushya M
- Aftab Muhammad
- Antony CJ

## Conclusion

Sprint 2 extends the Python CLI project into a database-backed Flask REST API.

The project demonstrates Flask application development, SQL operations, SQLAlchemy ORM, database migrations, business rule implementation, automated testing and API validation using Postman.


@'

## Extended Backend Implementation

The backend includes LightGBM forecasting, seasonal naive
baseline evaluation, WAPE-based model selection, forecast
explanations, scheduled processing, inventory replenishment,
approval workflows and purchase order lifecycle management.

### Verification

- 235 automated tests passed
- 8 MySQL concurrency checks passed
- 960 forecasts generated per complete dataset run
- 8 category evaluations
- 912 historical forecast comparisons

See [Backend Completion Report](docs/BACKEND_COMPLETION.md)
for implementation details, execution commands and limitations.

### Backend Verification

Run `python -m scripts.verify_backend` to verify accuracy,
database integrity and API response performance.

'@ | Add-Content -Encoding utf8 README.md