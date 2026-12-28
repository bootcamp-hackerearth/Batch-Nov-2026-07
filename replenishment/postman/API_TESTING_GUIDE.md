# Sprint 3 – Backend API Testing with Postman

## 1. What changed

The Sprint 2 collection was updated after the backend remediation before W6D2. The existing repository filename is retained, but the imported collection name identifies Sprint 3.

| Folder | Requests |
|---|---:|
| Sales | 16 |
| Forecasts | 24 |
| Accuracy | 7 |
| Replenishment Recommendations | 21 |
| Approval Workflow | 7 |
| Inventory | 5 |
| Master Data | 6 |
| Dashboard | 1 |
| **Total** | **87** |

The collection preserves the original 59 scenario IDs (some obsolete input scenarios were replaced) and adds 28 requests. It uses Postman Collection v2.1, collection variables and response checks.

## 2. Safe test setup — Windows CMD

Open a dedicated VS Code CMD terminal in:

```text
D:\capstone_sprint2\Batch-Nov-2026-07\replenishment
```

Start MySQL and install dependencies if necessary:

```cmd
python -m pip install -r requirements.txt
```

Select the existing isolated database:

```cmd
set "DB_NAME=replenishment_schema_test"
```

Verify the effective database (DATABASE_URL can override DB_NAME):

```cmd
python -c "from app import create_app; from app.extensions import db; app=create_app(); app.app_context().push(); assert db.engine.url.database == 'replenishment_schema_test'; print('Test database verified')"
```

If this assertion fails, stop and fix the environment. Do not connect Postman to your original database.

Confirm migrations:

```cmd
python -m flask --app run.py db current
```

Expected at this checkpoint: 9b46d89854a5 (head). If the test database is at an older revision, verify the target and upgrade. For a completely empty database, initialize the baseline schema following the main README before applying migrations.

The test database already contains synthetic weekly sales from earlier work. For a fresh isolated database, use the provided test seed script after schema initialization:

```cmd
python generate_ml_sample_sales.py
```

Start the isolated Flask test server (do not use the main port):

```cmd
python -m flask --app run.py run --port 5002 --no-reload
```

Keep the terminal open. Do not run the scheduler concurrently while manually testing forecast/approval flows.

## 3. Import the collection

1. Open Postman Desktop and select Import.
2. Choose the updated JSON collection in the postman folder.
3. Expand Sprint 3 – Replenishment API Testing (Backend).
4. Open the collection's Variables tab.

| Variable | Initial value | Purpose |
|---|---|---|
| base_url | http://127.0.0.1:5002 | Test server only |
| sku_id | ML-SKU001 | Seeded product |
| store_id | ML-STORE001 | Seeded store |
| category | Grocery | Accuracy category |
| run_id | empty | Captured from successful forecast creation |
| rec_id | empty | Captured from generation of a pending recommendation |
| decided_rec_id | empty | Captured after successful decision |

The scripts check expected responses and capture IDs. Ensure no environment or global variable overrides these values. A pre-request check flags a changed base_url, but it cannot verify the database used by the server. The Flask database assertion is essential.

Run requests individually, not the whole collection in the Runner. Many requests depend on earlier results, some create data, and CSV file selection is local.

## 4. Recommended execution order

### A. Verify read APIs first

Send M-01, M-04, M-06 and D-01. Confirm the seeded SKU, store and category exist. Then run the other master-data searches. Inventory I-02 returns current stock records; I-01 creates or updates the seeded pair with on_hand=10, on_order=0. I-03 to I-05 check invalid stock and unknown IDs.

### B. Generate forecasts

1. Send F-01 (default horizon). Expect 202 and verify run_id is populated.
2. Optional: send F-09 immediately while the first run is queued/running; expect 409. If the first run has completed, the second request may start another run and return 202 instead. In that case save its returned run_id manually and wait for it too.
3. Send F-17 repeatedly until status is completed. If failed, inspect the Flask logs.
4. Send F-10. Expect eight records for the seeded pair when the current pipeline has completed.
5. Test F-19 through F-24 for model and provisional filters. Empty arrays can be correct (only one selected model is stored per forecast).
6. F-02 through F-08 test invalid input, including the unsupported 12-week horizon. F-11 through F-16 and F-18 test invalid lookup and run IDs.
7. Send A-01. Inspect baseline_wape, model_wape, accepted, selected_model and run_id. Values depend on current data and training. A-02 to A-04 and A-06 cover invalid or missing categories. A-07 and A-08 are exploratory normalization/collation cases, not strict response-code assertions.

### C. Prepare daily history for replenishment

In a second CMD terminal in the same folder, select and verify the test database again, then run:

```cmd
set "DB_NAME=replenishment_schema_test"
python -c "from app import create_app; from app.extensions import db; app=create_app(); app.app_context().push(); assert db.engine.url.database == 'replenishment_schema_test'; print('Test database verified')"
python generate_daily_sample_sales.py
```

The sample generator provides the 56-day daily history for the seeded pair. It is synthetic test data, not a reconciliation of actual retail sales. Check the date range matches the forecasting history cutoff. If the generator reports existing records, do not delete them merely to rerun the test.

### D. Recommendation and approval workflow

| Order | Request | Expected result |
|---|---|---|
| 1 | R-06 | 201, recommendation generated; pending ID captured if value exceeds threshold |
| 2 | R-07 | 200, replenishment not required (high stock) |
| 3 | R-01 / R-18 | 200, pending/all lists |
| 4 | AP-01, AP-02, AP-04 | 400, invalid decision/missing rejection reason |
| 5 | AP-05 | 200, approved |
| 6 | AP-07 | 409, repeat decision |
| 7 | R-06 again | 201, new pending ID |
| 8 | AP-06 | 200, rejected |
| 9 | AP-07 | 409, repeat decision |
| 10 | AP-03 | 404, unknown recommendation |
| 11 | R-02–R-05, R-08–R-17, R-19–R-21 | Status filters, input validation, SKU/store/search |

R-06 requires eight forecast weeks, 56 daily sales dates, an active SKU and valid stock counts. In previous test execution, ML-SKU001 with zero stock produced an order value of INR 52,800 (pending at the INR 50,000 threshold), but this is not guaranteed. If it returns auto_approved, AP-05 and AP-06 cannot be run against that ID: use a test pair/order value above the configured threshold or a controlled test-only threshold configuration and restart the test server. Never alter the main database/configuration simply to force a test.

R-06 repeated manually creates new recommendations; the approved/rejected IDs are not reused. The capture script does not set rec_id for auto_approved responses. Clear any stale rec_id before starting a new approval workflow. Re-check R-18 and D-01 after decisions.

For malformed or missing JSON, Flask may return a framework error response (400/415); inspect rather than assume every error is JSON.

### E. CSV import regression (run after the forecasting walkthrough)

Select each CSV manually in the request's Body > form-data, key file, type File. Files live under postman/postman_test_data. Postman working-directory restrictions may require choosing the file again even though the JSON contains a relative path.

Existing fixtures reference TEST001, TEST002, TESTS001 and TESTS002. These may not all exist in the isolated database. Verify them via master lookups before S-01/S-10/S-15. If needed, use a **local copy** of the fixture and substitute existing test IDs for only the valid rows; preserve deliberately invalid IDs. Do not edit the shared original fixture just to make a test pass. The recommendation pair ML-SKU001 / ML-STORE001 should not be used for these CSV tests: its weekly history was generated separately from daily sales.

The simplest positive fixture for a test pair with no pre-existing legacy weekly total (save locally as a CSV and select it) is:

```csv
sku_id,store_id,sale_date,units,net_sales
TEST001,TESTS001,2026-10-05,20,1000
TEST001,TESTS001,2026-10-06,25,1250
```

Ensure TEST001 and TESTS001 are present (they are created by the existing acceptance tests), and verify the chosen dates do not conflict with legacy weekly records. If a 409 occurs, do not delete history: select a clean test week or supply the complete seven-day snapshot. For S-15 use the provided weekly_aggregation.csv on a clean test week; three days total 45 units and INR 2250.

| Requests | Expected result |
|---|---|
| S-01 | 200, all valid rows loaded, zero rejected |
| S-02, S-03, S-04 | 400, missing file/empty selection/invalid headers |
| S-05–S-09 | 200, zero loaded, all rows rejected |
| S-10 | 400, mixed valid/invalid batch rejected without partial save |
| S-11–S-14 | 200, zero loaded, all rows rejected |
| S-15 | 200, correct weekly aggregation |
| S-16 | 200, same file as S-01, no double-counting |

For idempotency and aggregation, verify stored totals via read-only database queries; a 200 response alone does not prove aggregation is correct. S-16 must upload exactly the same file used by S-01. For S-10 confirm a valid row is actually valid, otherwise the all-invalid response may be 200. Positive imports require known master IDs. Recheck forecast history before running a new forecasting scenario after CSV imports.

## 5. Automated regression tests

In CMD with the test database selected and verified:

```cmd
python -m pytest tests -q
```

Last reported result: **61 passed**. The acceptance test guard deliberately rejects replenishment_db. Do not bypass the guard.

For database schema verification:

```cmd
python -m flask --app run.py db check
```

Expected: No new upgrade operations detected.

## 6. Scheduler verification (separate from Postman)

With the test database verified, stop any ongoing forecast or scheduler before running a one-shot job.

```cmd
python run_scheduler.py --job forecast
python run_scheduler.py --job replenishment
```

Check logs for successful generation, skips and failures. Confirm inventory exists, daily sales are available and forecasts have completed before expecting new recommendations. Repeat scheduled replenishment checks are covered by acceptance tests. To inspect the regular schedule, use `python run_scheduler.py` and Ctrl+C to stop.

## 7. Finish testing

Stop the test server with Ctrl+C, then clear the temporary database environment selection in each CMD terminal:

```cmd
set "DB_NAME="
```

Keep the test database for later frontend development and regression testing. Never commit .env, generated model artifacts or database dumps.

## 8. Verification status and limits

The 87-request collection is an updated static regression suite; it has not been executed end-to-end in Postman against your local running app. The HTTP expectations are based on the implemented backend contract and the CMD/test results reported so far. Data-dependent results, old CSV fixtures, concurrent forecast timing and framework error responses require the manual checks described above. Record actual observed pass/fail results after execution rather than marking them all as verified.
