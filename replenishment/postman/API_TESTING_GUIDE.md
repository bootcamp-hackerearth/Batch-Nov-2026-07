# Sprint 2 – Replenishment API Testing

## Overview

This folder contains the Postman collection used to test the Sprint 2 Replenishment API.

The collection includes 59 API requests organized into five folders, covering positive, negative, validation, and business logic scenarios.

## Collection Details

- **Collection Name:** Sprint 2 – Replenishment API Testing
- **Export Format:** Postman Collection v2.1
- **Total Requests:** 59
- **Total Folders:** 5

## Folder Structure

| Folder | Description |
|---|---|
| Sales | Sales CSV import and validation |
| Forecasts | Forecast run creation and forecast retrieval |
| Accuracy | Baseline forecast accuracy evaluation |
| Replenishment Recommendations | Recommendation generation and status filtering |
| Approval Workflow | Recommendation approval and rejection |

## Prerequisites

Before running the requests:

1. Python environment must be configured.
2. MySQL Server must be running.
3. The project database must be available.
4. Required Python packages must be installed.
5. Flask application must be running.

## Running the Application

From the project directory, start the Flask application:

```bash
python run.py
```

Base URL:

```text
http://127.0.0.1:5000
```

## Importing the Postman Collection

1. Open Postman.
2. Click **Import**.
3. Select `Sprint_2_Replenishment_API_Testing.postman_collection.json`.
4. Import the collection.
5. Expand the five folders to access the API requests.

## Test Data

The `postman_test_data/` directory contains CSV files used for testing the Sales CSV import endpoint.

## Collection File

`Sprint_2_Replenishment_API_Testing.postman_collection.json`

