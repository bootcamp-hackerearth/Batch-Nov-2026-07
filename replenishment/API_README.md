# RET-CP-01 - Demand Forecasting and Replenishment API

## 1. Project Overview

This project provides REST APIs for supermarket demand forecasting and replenishment management using Flask, Python, and MySQL.

## 2. Technology Stack

- Python 3.10
- Flask
- Flask-SQLAlchemy
- SQLAlchemy
- MySQL
- PyMySQL
- Flask-Migrate
- Alembic
- Pytest

## 3. Project Setup

### Clone the repository

```bash
git clone <repository-url>
cd Batch-Nov-2026-07/replenishment
```

### Create virtual environment

```bash
python -m venv venv
```

### Activate virtual environment (Windows)

```powershell
.\venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Environment Configuration

Create a `.env` file inside the `replenishment` folder.

```env
DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/replenishment_sprint2_db
SECRET_KEY=your-strong-secret-key
```

Replace `YOUR_PASSWORD` with your MySQL password.

Do not commit the `.env` file to Git.

## 5. Database Setup

Create the database in MySQL:

```sql
CREATE DATABASE replenishment_sprint2_db;
```

Apply database migrations:

```bash
flask --app app db upgrade
```

## 6. Run the Application

```bash
flask --app app run --host 127.0.0.1 --port 5000
```

Base URL:

`http://127.0.0.1:5000`

## 7. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/sales/import` | Import sales CSV |
| POST | `/api/v1/forecasts/runs` | Generate forecasts |
| GET | `/api/v1/forecasts` | Retrieve forecasts |
| GET | `/api/v1/accuracy` | Retrieve forecast accuracy |
| GET | `/api/v1/recommendations` | Retrieve recommendations |
| POST | `/api/v1/recommendations/{rec_id}/decision` | Approve or reject recommendation |

### Sales Import

Upload a CSV file using multipart form-data.

### Forecast Run

Generate forecasts using the supported forecast horizon.

### Forecast Retrieval

Optional query parameters:

- `sku_id`
- `store_id`

### Forecast Accuracy

Optional query parameter:

- `category`

### Recommendations

Optional query parameter:

- `status=pending`

### Recommendation Decision

Submit an approval or rejection decision using the recommendation ID.

## 8. Testing

Run all tests:

```bash
python -m pytest -v
```

## 9. Database Migrations

Create a migration after making model schema changes:

```bash
flask --app app db migrate -m "Describe schema changes"
```

Apply migrations:

```bash
flask --app app db upgrade
```

## 10. Security

- Database credentials are stored in `.env`.
- Secret key is loaded from environment variables.
- `.env` is excluded through `.gitignore`.
- Never commit database credentials or secrets to Git.
