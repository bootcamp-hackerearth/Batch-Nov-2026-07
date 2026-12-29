# Traceability matrix

| Requirement | Test | Status |
|---|---|---|
| BR-01 daily forecasts for fast movers | test_jobs_run_on_the_required_schedule | Partial: forecasts are weekly (F-10) |
| BR-02 lead time and MOQ | T-02, T-03, test_recommendation_follows_f06 | Met |
| BR-03 accuracy by SKU group | T-06, test_run_reports_holdout_accuracy | Met (by category) |
| AC-01 promotion uplift forecast and explained | test_model_is_used_when_it_beats_the_baseline (forecast only) | Partial: LightGBM categories only |
| AC-02 approval above threshold | T-04, T-05, test_expensive_order_waits_for_approval | Met |
| FR-03 automatic orders within limits | test_recommendation_follows_f06 | Partial: status only, no purchase order sent |
| R-05 returns | T-01, test_returns_are_stored_without_changing_sales | Met |
| R-07 model only if better | test_model_is_used_when_it_beats_the_baseline | Met |
| F-07 roles | test_login_and_roles | Met |

## Not implemented
Metrics, tracing, automatic alerts, supplier and POS integrations, performance and penetration tests, infrastructure as code, React frontend.
