# Retail Replenishment

A Flask API for weekly sales ingestion, baseline demand forecasting, inventory-based replenishment recommendations and approval decisions.

## Main replenishment logic

The baseline engine uses these calculations:

- Daily demand observations are estimated as weekly units divided by seven.
- Safety stock = service-level Z × population standard deviation of daily demand × square root of lead time in days.
- Reorder point = average daily demand × lead time in days + safety stock.
- Inventory position = on-hand + on-order − reserved.
- Initial order quantity = max(0, reorder point − inventory position).
- Positive quantities are raised to the next case-pack multiple, with MOQ applied.
- Order value = order quantity × unit cost.
- Order value less than or equal to the configured approval threshold is auto-approved; a higher value remains pending.

These are explicit baseline assumptions for this implementation. Confirm the precise formula and boundary behavior against the project's TDD before presenting it as the official business specification.

## Setup (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with your MySQL username and password.

## Create the MySQL database and user

Run in MySQL as an administrator:

```sql
CREATE DATABASE retail_replenishment
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'retail_user'@'localhost' IDENTIFIED BY 'change_me';
GRANT ALL PRIVILEGES ON retail_replenishment.* TO 'retail_user'@'localhost';
FLUSH PRIVILEGES;
```

Set `DATABASE_URL` in `.env`:

```text
mysql+pymysql://retail_user:change_me@localhost:3306/retail_replenishment
```

## Create tables with Flask-Migrate

```powershell
$env:FLASK_APP = "run.py"
flask db init
flask db migrate -m "create retail replenishment tables"
flask db upgrade
```

`flask db init` is needed only once. Commit the generated `migrations` directory. For later model changes:

```powershell
flask db migrate -m "describe schema change"
flask db upgrade
```

## Seed sample data

```powershell
python -m scripts.seed_data
```

Or import the sample CSV through the API after seeding SKU and store records.

## Run the application

```powershell
python run.py
```

Health check: `GET http://127.0.0.1:5000/api/v1/health`

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/skus` | Create a SKU |
| POST | `/api/v1/stores` | Create a store |
| POST | `/api/v1/inventory` | Create/update inventory position |
| POST | `/api/v1/sales/import` | Import CSV using multipart field `file` |
| POST | `/api/v1/forecasts/runs` | Generate moving-average forecasts |
| GET | `/api/v1/forecasts?sku_id=SKU-001&store_id=STORE-001` | List forecast rows |
| POST | `/api/v1/replenishment/SKU-001/STORE-001` | Generate a replenishment recommendation |
| GET | `/api/v1/recommendations?status=pending` | List recommendations |
| POST | `/api/v1/recommendations/1/decision` | Approve/reject a pending recommendation |
| GET | `/api/v1/accuracy` | Reserved; returns 501 until holdout actuals are modeled |

### Example decision request

```json
{
  "approver": "store-manager",
  "decision": "rejected",
  "reason": "Stock room capacity is limited"
}
```

A rejection requires a reason. A recommendation can be decided only once.

## Tests

```powershell
pytest -q
```

Tests use an in-memory SQLite database and do not require MySQL.

## Important scope notes

- The six core business tables are SKU, Store, SalesWeekly, Forecast, ReplenishmentRec and Approval.
- `inventory_position` is an additional table because the replenishment calculation needs on-hand, on-order and reserved stock.
- Forecast run locking is not production-grade in this starter; a persistent forecast-run table and transaction-level locking should be added if concurrent requests must be prevented reliably.
- The accuracy endpoint needs persisted holdout actuals and evaluation results before it can return WAPE by model.
- Confirm exact endpoint payloads and response schemas with TDD section 14 before final submission.
