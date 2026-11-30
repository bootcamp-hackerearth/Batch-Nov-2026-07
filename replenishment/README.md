# RET-CP-01 · Demand Forecasting & Replenishment

**Domain:** Retail · **Sub-domain:** Supply Chain & Logistics · **Pod:** 7

## Problem statement

Replenishment is based on fixed minimums and past averages, so popular items
run out while slow sellers tie up stock. Forecasts ignore promotions, weather
and local events.

**Impact:** stock-outs lose sales; excess inventory increases carrying cost and
markdown risk.

**Root causes**
- Static reorder points not updated for demand changes
- Promotional effects not included in forecasts
- Forecast accuracy not measured at SKU and location level

## What we are building

A service that forecasts weekly demand for each SKU and store, then recommends
replenishment orders that respect lead times, safety stock and approval limits.
Every recommendation is explained to the planner.

**Who it is for:** replenishment planners (explainable recommendations), supply
chain managers (service-level control), store managers (reliable availability).

**Success measures:** WAPE improvement vs baseline; in-stock rate above 95%;
reduced inventory days of supply.

## Feature map

| ID | Feature | Module |
|----|---------|--------|
| F-01 | Import sales history | `app/ingest/importer.py` |
| F-02 | Build features | `app/features/features.py` |
| F-03 | Seasonal naive baseline | `app/models/baseline.py` |
| F-04 | Machine learning forecast (LightGBM) | `app/models/lgbm.py` |
| F-05 | Accuracy report (WAPE) | `app/accuracy/wape.py` |
| F-06 | Replenishment recommendation | `app/replenish/rules.py` |
| F-07 | Approval workflow | `app/approval/workflow.py` |
| F-08 | Explanations | `app/replenish/rules.py` |
| F-09 | New product handling | `app/models/` |
| F-10 | Scheduled runs | `app/jobs/scheduler.py` |

## Repository structure

```
replenishment/
  app/
    api/         routes
    ingest/      importer.py (F-01)
    features/    features.py (F-02)
    models/      baseline.py (F-03), lgbm.py (F-04)
    accuracy/    wape.py (F-05)
    replenish/   rules.py (F-06)
    approval/    workflow.py (F-07)
    jobs/        scheduler.py (F-10)
  tests/
    unit/
    acceptance/  T-01 to T-09
  data/sample/   sales_sample.csv (scripts/make_sample.py, seed 42)
  README.md
```

## Setup

_Yet to be added_

## Design decisions

_Yet to be added_

## Known limits

_Yet to be added_
