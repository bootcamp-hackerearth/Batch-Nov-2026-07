# B06 — Integrated replenishment engine

**Task:** Backend correction — F-06 recommendations and F-08 explanations  
**Commit:** a8e6672  
**Git message:** feat: Integrated replenishment engine with forecasts and daily sales  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Integrated the recommendation service with completed forecasts, daily sales variability, stock quantities, supplier constraints and approval rules. Added daily sales storage and discontinued SKU flag.

## 2. Why we did it

Correct replenishment needs both expected demand and uncertainty. Calculating safety stock from true daily observations is preferable to treating weekly aggregates as daily data. Discontinued products must not generate new recommendations.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `README.md` | Setup and project workflow documentation. |
| Modified | `app/api/forecast_routes.py` | Forecast, accuracy and replenishment REST endpoints. |
| Modified | `app/explanations/drivers.py` | Human-readable reasons for recommendations. |
| Modified | `app/ingest/importer.py` | CSV validation, aggregation and database writes. |
| Modified | `app/models/__init__.py` | Exposes models and registers them with ORM metadata. |
| Added | `app/models/sales_daily.py` | Daily sales ORM model with compound key. |
| Modified | `app/models/sku.py` | SKU constraints, product metadata and lifecycle flag. |
| Added | `app/services/replenishment.py` | Coordinates forecasts, daily sales and recommendation persistence. |
| Added | `generate_daily_sample_sales.py` | Generates synthetic daily sales for safety-stock tests. |
| Added | `migrations/versions/081f61d556e0_added_daily_sales_and_discontinued_sku_.py` | Versioned Alembic schema upgrade and downgrade. |
| Added | `tests/acceptance/test_replenishment_pipeline.py` | Automated tests for replenishment pipeline. |
| Modified | `tests/acceptance/test_sales_import.py` | Automated tests for sales import. |

## 4. Implementation and workflow

- Migration `081f61d556e0` adds sales_daily and sku.is_discontinued. Existing weekly history is not automatically split into fabricated daily values.
- CSV import stores daily records and weekly aggregates. The later B07 commit refines snapshot consistency.
- Validate stock inputs as whole non-negative numbers; retrieve 8 continuous forecast weeks from a completed run.
- Require all 56 prior daily records and compute population standard deviation using pstdev.
- Calculate daily demand = 8-week forecast / 56, safety stock = Z × sigma × sqrt(lead days), reorder point = daily demand × lead days + safety stock.
- If stock position is below reorder point, compute order quantity from the eight-week demand plus safety stock minus stock position, round up to case-pack/MOQ, multiply by unit cost, and write a recommendation plus three human-readable drivers.
- Order value ≤ configured threshold becomes auto_approved; above it is pending for manual approval.

## 5. Technical concepts used

Schema migration, time-window validation, population standard deviation, reorder point, supplier constraints, business rule status, explanatory drivers.

## 6. Testing and validation

- Backed up the main database and upgraded both test and main schema; migration checks clean.
- 56-day sample: 513.33 forecast units, sigma 2.61, safety stock 11.40, reorder point 75.57, quantity 528, order value ₹52,800 → pending at ₹50,000 threshold.
- High stock: no recommendation; discontinued SKU: HTTP 400; manual approval and threshold override (₹60,000 → auto_approved) verified.
- 51 tests passed.

## 7. Limitations and follow-up

Complete true daily history is required; a weekly-only dataset cannot generate valid safety-stock estimates. The manual generate endpoint did not yet prevent duplicate recommendations; do not claim it is concurrency-safe. A prior auto-approved ₹52,800 record was intentionally created with a temporary ₹60,000 threshold during testing.



## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat a8e6672
git show a8e6672
```
