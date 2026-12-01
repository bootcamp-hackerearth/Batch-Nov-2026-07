# RET-CP-01 · User Stories (F-01 to F-10)

Source: RET-CP-01 BRD section 16 (features), section 17 (rules), section 18 (tests) and TDD sections 13-16.
Roles: **Planner** = replenishment planner · **Category manager** approves orders above the threshold · **Supply chain manager** · **Data analyst / Developer**.

---

## F-01 · Import sales history
**Story:** As a planner, I want to upload daily sales per SKU and store from a CSV (or API) so that the system has clean sales history to forecast from.

**Acceptance criteria**
1. Each row must have `sku_id`, `store_id`, `sale_date`, `units`, `net_sales`. A file with a wrong header returns HTTP 400.
2. A row with `units < 0` is rejected unless it comes from the returns feed (a separate file). *(R-05)*
3. The response is `{rows_loaded, rows_rejected, reasons[]}`; rejected rows are excluded from `rows_loaded`.
4. Valid daily rows are aggregated into weekly buckets; a week starts on Monday (ISO week).

**Tests:** T-01 (row with units = -3 and no returns flag is rejected; `reasons` contains "negative units")
**Rules:** R-05 · **Module:** `app/ingest/importer.py` · **Endpoint:** `POST /api/v1/sales/import`

---

## F-02 · Build features
**Story:** As a data scientist, I want weekly features for each SKU-store so that the ML model can learn demand patterns including promotions and holidays.

**Acceptance criteria**
1. For each SKU, store and week compute `lag_1w`, `lag_4w`, `lag_52w` (units 1, 4 and 52 weeks earlier); the value is 0 if that week is missing.
2. `rolling_mean_4w` is computed for each week.
3. `week_of_year` is between 1 and 53.
4. `promo_flag` = 1 if a promotion covered at least 3 days of the week, otherwise 0.
5. `holiday_flag` = 1 if a national holiday falls in the week, otherwise 0.
6. A 60-week synthetic dataset produces all feature columns; `lag_52w` is 0 where history is missing.

**Tests:** unit test on 60-week synthetic data (TDD build step 3)
**Module:** `app/features/features.py`

---

## F-03 · Seasonal naive baseline
**Story:** As a planner, I want a simple seasonal forecast so that we have a baseline to prove the ML model is better.

**Acceptance criteria**
1. Forecast for week *t* = units in week *t-52* x ratio.
2. ratio = (sum of units, weeks t-4..t-1) / (sum of units, weeks t-56..t-53).
3. If the denominator is 0, or the ratio cannot be computed, ratio = 1.0.
4. The function is pure (same input gives same output, no database access).
5. Baseline WAPE for the synthetic data matches a hand calculation on one category.

**Tests:** unit tests for normal case and zero-denominator case
**Module:** `app/models/baseline.py`

---

## F-04 · Machine learning forecast
**Story:** As a planner, I want an ML forecast that uses promotions and seasonality so that predictions are more accurate than the baseline.

**Acceptance criteria**
1. One LightGBM regressor is trained per category, not per SKU.
2. Training uses the last 104 weeks and the F-02 features.
3. The model predicts the next 8 weeks. *(R-06)*
4. The model file, training date and feature list are saved together.
5. Forecast rows are stored with `model = lgbm_<category>`.

**Tests:** unit test that one model file is produced per category with metadata
**Rules:** R-06 · **Module:** `app/models/lgbm.py`

---

## F-05 · Accuracy report
**Story:** As a supply chain manager, I want WAPE for the model and the baseline per category so that I know whether the model should be trusted.

**Acceptance criteria**
1. The last 8 weeks are held out.
2. WAPE = sum of absolute errors / sum of actuals, per category, for both baseline and model; reported as a percentage with one decimal.
3. If the denominator is 0, WAPE is undefined and the model is rejected.
4. A model is accepted only if its WAPE is lower than the baseline WAPE for that category; otherwise the baseline is used and the decision is logged. *(R-07)*
5. `GET /api/v1/accuracy?category=` returns `{baseline_wape, model_wape, accepted}`; 404 if no run exists.

**Tests:** T-06 (actuals [10, 12], forecasts [9, 15]: numerator = 4, denominator = 22, WAPE = 18.2%)
**Rules:** R-07 · **Module:** `app/accuracy/wape.py`

---

## F-06 · Replenishment recommendation
**Story:** As a planner, I want recommended order quantities that respect lead time, safety stock, MOQ and case pack so that stores avoid stock-outs without over-ordering.

**Acceptance criteria**
1. `daily_demand = forecast_units_8w / 56`.
2. `safety_stock = 1.65 x sigma_daily x sqrt(lead_time_days)`, where sigma_daily is the standard deviation of daily units over the last 56 days. *(R-02)*
3. `reorder_point = daily_demand x lead_time_days + safety_stock`.
4. A recommendation is created only if `on_hand + on_order < reorder_point`.
5. `order_qty = max(moq, forecast_units_8w + safety_stock - (on_hand + on_order))`, rounded up to a multiple of `case_pack`, never below `moq`. *(R-03)*
6. No recommendation is created for a discontinued SKU (no forecast row in the last 8 weeks). *(R-08)*

**Tests:** T-02 (sigma_daily = 4, lead_time = 5 gives safety_stock = 14.76) · T-03 (raw order = 23, case_pack = 6, moq = 0 gives order_qty = 24)
**Rules:** R-02, R-03, R-08 · **Module:** `app/replenish/rules.py`

---

## F-07 · Approval workflow
**Story:** As a category manager, I want large orders to wait for my approval so that spending stays within limits.

**Acceptance criteria**
1. `order_value = order_qty x unit_cost`.
2. If `order_value <= 50,000 INR`, status = `auto_approved`; if above, status = `pending`. *(R-01)*
3. A category manager can approve or reject a `pending` recommendation; rejection requires a reason.
4. `approved`, `rejected` and `auto_approved` are final; no other status changes are allowed.
5. `POST /api/v1/recommendations/{rec_id}/decision` returns: 400 if rejecting with an empty reason, 404 for an unknown id, 409 if the recommendation is not pending.
6. Each decision is recorded with approver, decision, reason and time (UTC).

**Tests:** T-04 (50,000.00 gives auto_approved) · T-05 (50,001.00 gives pending) · T-08 (reject with empty reason gives 400, status unchanged) · T-09 (approve on an approved rec gives 409, status unchanged)
**Rules:** R-01 · **Module:** `app/approval/workflow.py`

---

## F-08 · Explanations
**Story:** As a planner, I want each recommendation to show its top three drivers so that I can understand and trust it.

**Acceptance criteria**
1. Every recommendation stores exactly its top three drivers as text.
2. Drivers use planner-friendly wording, for example: "Forecast next 8 weeks: 412 units", "Safety stock for 5-day lead time: 15 units", "On hand and on order: 30 units".
3. Driver numbers match the values used in the calculation.
4. Drivers are returned in the recommendations API response.

**Tests:** unit test that the drivers list has three entries matching the inputs
**Module:** `app/replenish/rules.py` · **Endpoint:** `GET /api/v1/recommendations`

---

## F-09 · New product handling
**Story:** As a planner, I want a sensible forecast for new SKUs so that they can be replenished before they have much history.

**Acceptance criteria**
1. If a SKU-store has fewer than 8 weeks of history, forecast = category average weekly units per store x 0.8. *(R-04)*
2. Such forecast rows have `provisional = true`.
3. SKU-stores with 8 or more weeks of history use the normal model, with `provisional = false`.

**Tests:** T-07 (SKU with 5 weeks of history gives provisional = true and units = category average x 0.8)
**Rules:** R-04 · **Module:** `app/models/`

---

## F-10 · Scheduled runs
**Story:** As a supply chain manager, I want forecasts and recommendations to run automatically so that planners start each day with fresh numbers.

**Acceptance criteria**
1. Retrain and forecast every Sunday at 02:00 IST.
2. Generate recommendations every day at 06:00 IST, after the daily sales import completes.
3. The weekly retraining job finishes before 05:30 IST so the 06:00 run uses the new forecast. *(R-06)*
4. All schedules use the Asia/Kolkata timezone.
5. The job log shows the Sunday retrain and the daily 06:00 recommendation runs.
6. Starting a forecast run while one is in progress returns 409.

**Tests:** unit test of the schedule definition; job log check
**Rules:** R-06 · **Module:** `app/jobs/scheduler.py`

---

## Traceability summary

| Story | Rules | Tests |
|-------|-------|-------|
| F-01 | R-05 | T-01 |
| F-02 | - | synthetic data unit test |
| F-03 | - | unit tests |
| F-04 | R-06 | unit test |
| F-05 | R-07 | T-06 |
| F-06 | R-02, R-03, R-08 | T-02, T-03 |
| F-07 | R-01 | T-04, T-05, T-08, T-09 |
| F-08 | - | unit test |
| F-09 | R-04 | T-07 |
| F-10 | R-06 | schedule test |
