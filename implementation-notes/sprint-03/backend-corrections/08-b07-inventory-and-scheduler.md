# B07 — Inventory stock and automatic jobs

**Task:** Backend correction — automation and stock snapshots  
**Commit:** 52b94ea  
**Git message:** feat: Added automated forecasting and replenishment scheduler  
**Branch:** `dhanush_pod7_sprint3`

> Evidence: Commit and changed files verified from the uploaded project Git archive; results recorded in the project conversation.

## 1. What we did

Added persisted inventory snapshots, inventory read/update endpoints and a separate APScheduler process for weekly forecasting and daily replenishment. Improved daily-to-weekly import consistency.

## 2. Why we did it

A scheduled job cannot generate recommendations without current stock information. A separate scheduler process avoids accidentally starting background jobs every time the development web server reloads.

## 3. Files added and modified

Paths are relative to the `replenishment/` directory.

| Change | File | Responsibility |
|---|---|---|
| Modified | `README.md` | Setup and project workflow documentation. |
| Modified | `app/__init__.py` | Application factory and blueprint registration. |
| Added | `app/api/inventory_routes.py` | Read and update persisted stock snapshots. |
| Modified | `app/ingest/importer.py` | CSV validation, aggregation and database writes. |
| Modified | `app/models/__init__.py` | Exposes models and registers them with ORM metadata. |
| Added | `app/models/inventory_stock.py` | Per-SKU/store stock position and update timestamp. |
| Added | `app/scheduler/__init__.py` | Scheduler package initialization. |
| Added | `app/scheduler/jobs.py` | Scheduled forecasting/replenishment business workflows. |
| Added | `app/scheduler/scheduler.py` | Defines recurring APScheduler triggers. |
| Added | `migrations/versions/9b46d89854a5_added_inventory_stock_table.py` | Versioned Alembic schema upgrade and downgrade. |
| Modified | `requirements.txt` | Python dependency declarations. |
| Added | `run_scheduler.py` | Separate scheduler process / on-demand job entry point. |
| Added | `tests/acceptance/test_scheduler.py` | Automated tests for scheduler. |

## 4. Implementation and workflow

- Migration `9b46d89854a5` creates inventory_stock with SKU/store composite key, on_hand, on_order and updated_at.
- GET /api/v1/inventory reads inventory; PUT /api/v1/inventory updates validated snapshots.
- `python run_scheduler.py` schedules forecast/retraining Sunday 02:00 and replenishment daily 06:00 in Asia/Kolkata.
- The forecast job checks active runs and sales availability; it calls the same pipeline.
- The replenishment job skips discontinued SKUs, stale inventory, missing yesterday sales, non-current forecasts and existing pending/approved/auto-approved recommendations. Returns generated/skipped/failed counts.
- Strengthen importer: daily snapshots update daily values, recalculate weekly totals using stored daily values. Reject unsafe mixed-invalid snapshots and legacy weekly totals that cannot be reconciled with daily records instead of inventing daily data.

## 5. Technical concepts used

APScheduler cron triggers, separate process, upsert, timestamps, data reconciliation, idempotency checks and context management.

## 6. Testing and validation

Inventory PUT/GET returned HTTP 200. Scheduler startup logged both jobs and timezone. Manual replenishment job correctly skipped an existing recommendation. Fixed a test visibility problem with session state; 3 scheduler tests and 54 full suite tests passed. Main DB backed up before migration; db check clean.

## 7. Limitations and follow-up

Scheduler skip logic is not a database uniqueness constraint or a guarantee for multiple concurrent scheduler instances. Manual generate may still duplicate recommendations. Scheduler must be running for automatic jobs; a current inventory and yesterday's sales are required.

## 9. Inspect the actual change

From the repository root:

```cmd
git show --stat 52b94ea
git show 52b94ea
```
