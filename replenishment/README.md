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
- MySQL Server
- MySQL Workbench (optional)
- Visual Studio Code
- Postman

### 1. Clone the Repository

```bash
git clone https://github.com/bootcamp-hackerearth/Batch-Nov-2026-07.git
cd Batch-Nov-2026-07/replenishment
```

### 2. Install Dependencies

```bash
pip install Flask==2.3.3 Flask-SQLAlchemy==3.0.5 PyMySQL==1.2.4 python-dotenv Flask-Migrate pytest pandas
```

### 3. Create the Database

Open MySQL Workbench and execute:

```sql
CREATE DATABASE replenishment_db;
```

### 4. Configure Environment Variables

Create a `.env` file inside the `replenishment` folder.

```env
DB_PASSWORD=your_mysql_password
SECRET_KEY=your_secret_key
```

Use your own MySQL password and a secret key. Do not commit the `.env` file to GitHub.

### 5. Run the Application

From the `replenishment` directory:

```bash
python run.py
```

The API runs at:

```text
http://127.0.0.1:5000
```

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

**Developed by POD 07 | Batch November 2026 | UST Capstone Project**
