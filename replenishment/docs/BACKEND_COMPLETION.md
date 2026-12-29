# Backend Completion Report

## Project Information

- Project: Demand Forecasting & Replenishment
- Domain: Supermarket Retail
- Developer: Mohammed Shameem S
- Team: POD 07
- Branch: mohammed-shameem-s-sprint3

## Technology Stack

Python, Flask, MySQL, Flask-SQLAlchemy, Flask-Migrate, NumPy, Pandas, Scikit-learn, LightGBM, APScheduler, Postman and pytest.

## Implemented Features

- Product and store catalogue management.
- Daily sales ingestion and weekly aggregation.
- Historical demand feature engineering.
- Seasonal naive baseline forecasting.
- Category-based LightGBM forecasting.
- Historical holdout WAPE evaluation.
- Automatic category-level model selection.
- Eight-week demand forecasting.
- Provisional forecasting for limited history.
- Forecast contribution explanations.
- Inventory-based replenishment calculations.
- MOQ and case-pack rounding.
- Automatic and manual approval workflows.
- Purchase order placement and stock receipt.
- Scheduled forecasting and replenishment.
- Concurrent forecast request protection.
- Database deadlock retry handling.
- Manual abandoned-run recovery.
- Dashboard and frontend supporting APIs.

## Demonstration Dataset

The application uses a synthetic supermarket dataset containing:

| Entity | Records |
|---|---:|
| Products | 40 |
| Categories | 8 |
| Stores | 3 |
| Daily sales | 131,040 |
| Weekly sales | 18,720 |
| Inventory | 120 |
| Promotions | 2,942 |
| Holidays | 15 |
| Forecasts per run | 960 |
| Historical comparisons per run | 912 |

## Verification Results

- Automated tests: 235 passed.
- MySQL concurrency checks: 8 passed.
- Successful concurrent forecasting: one successful worker and one skipped worker.
- Forecast records generated: 960.
- Category evaluations: 8.
- Historical comparisons: 912.

Run the final backend verification script and Postman collection to obtain the latest accuracy, latency and API assertion results.

## Application Execution

Activate the Python virtual environment and configure the environment variables.

Apply migrations:

```powershell
python -m flask --app run db upgrade
```

Start the API server:

```powershell
python -m flask --app run run
```

Start the scheduler in a separate terminal:

```powershell
python -m scripts.run_scheduler
```

Run automated verification:

```powershell
python -m pytest -q
python -m scripts.verify_backend
```

## Scheduling

- Weekly forecasting: Sunday at 02:00 IST.
- Daily replenishment: 06:00 IST.
- Forecast queue polling: every two seconds.

## Known Limitations

- Forecast accuracy is evaluated using synthetic data.
- Overall WAPE below 5% has not been established.
- Additional hyperparameter tuning is deferred.
- Unexpected worker termination requires manual recovery.
- Purchase orders support full receipt only.
- Production authentication, deployment and load testing remain outside the current implementation.

## Next Phase

Develop a responsive frontend using HTML5, CSS3, Bootstrap 5 and JavaScript ES6+, integrated with the existing REST APIs.