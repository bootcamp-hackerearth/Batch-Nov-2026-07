# RET-CP-01 · Traceability matrix (Sprint 1)

Every feature (F), business rule (R) and acceptance test (T) from the BRD, and the pytest tests that prove it.
Run all of them with `python -m pytest`. Coverage: `python -m pytest --cov=app --cov-report=term-missing`.

## Features

| ID | Feature | Module | Proving tests |
|----|---------|--------|---------------|
| F-01 | Import sales history | `app/ingest/importer.py` | `test_import.py`: `test_weekly_and_daily_aggregation`, `test_negative_units_rejected_with_reason`, `test_bad_rows_are_rejected_with_a_reason`, `test_wrong_header_raises`, `test_returns_feed_accepts_negative_units` |
| F-02 | Build features | `app/features/features.py` | `test_features.py`: `test_feature_row_by_hand`, `test_flags_and_week_of_year`, `test_missing_history_is_zero`, `test_60_week_dataset` |
| F-03 | Seasonal naive baseline | `app/models/baseline.py` | `test_baseline.py`: `test_seasonal_naive_hand_calculation`, `test_level_ratio_falls_back_to_one`, `test_baseline_class` |
| F-04 | LightGBM per category | `app/models/lgbm.py` | `test_models.py`: `test_forecaster_lifecycle_and_read_only_properties`, `test_save_and_load_round_trip`, `test_training_data_window_and_warmup`, `test_forecast_horizon_feeds_predictions_back` |
| F-05 | Accuracy report (WAPE) | `app/accuracy/wape.py`, `report.py` | `test_accuracy.py`: `test_wape`, `test_decide_r07`; `test_models.py`: `test_build_report_on_the_sample_data`, `test_dairy_baseline_wape_by_hand` |
| F-06 | Replenishment recommendation | `app/replenish/rules.py`, `planner.py` | `test_rules.py`: `test_reorder_decision_example`, `test_no_recommendation_when_stock_is_enough`; `test_planner.py`: `test_plan_end_to_end`, `test_sigma_daily_by_hand` |
| F-07 | Approval workflow | `app/approval/workflow.py` | `test_workflow.py`: `test_submit_sets_status_from_the_threshold`, `test_approve_and_reject_flow`, `test_auto_approved_is_final` |
| F-08 | Explanations | `app/replenish/rules.py` | `test_rules.py`: `test_explain_drivers_brd_example`, `test_explain_drivers_other_third_lines`, `test_there_are_always_three_drivers` |
| F-09 | New product handling | `app/models/new_product.py` | `test_models.py`: `test_new_product_forecast_by_hand`, `test_t07_on_the_sample_data` |
| F-10 | Scheduled runs | `app/jobs/scheduler.py`, `pipeline.py` | `test_scheduler.py`: `test_weekly_runs_are_sundays_at_0200`, `test_daily_runs_are_at_0600`, `test_a_week_of_runs`; `test_pipeline.py`: `test_daily_run_creates_recommendations_then_skips_them` |

## Business rules

| Rule | Statement | Where enforced | Proving tests |
|------|-----------|----------------|---------------|
| R-01 | Auto-approve up to 50,000 INR, above needs approval | `rules.approval_status`, `workflow.submit`, `rule_checks.verify_order` | `test_approval_status_t04_t05`, `test_submit_sets_status_from_the_threshold`, `test_r01_a_different_threshold_is_caught` |
| R-02 | Safety stock uses z = 1.65 | `rules.calc_safety_stock`, `rule_checks.verify_order` | `test_safety_stock_t02`, `test_r02_a_different_z_is_caught` |
| R-03 | Order quantity is a multiple of case pack, not below MOQ | `rules.order_quantity`, `rule_checks.verify_order` | `test_order_quantity`, `test_r03_pack_and_moq_are_caught` |
| R-04 | Fewer than 8 weeks of history is provisional | `new_product.forecast_new_products`, `forecast_rules.verify_provisional_flags` | `test_r04_provisional_exactly_below_eight_weeks`, `test_r04_wrong_flag_or_model_is_caught`, `test_r04_an_established_series_must_not_be_provisional` |
| R-05 | Negative units only from the returns feed | `importer._parse_row`, `forecast_rules.verify_no_negative_units` | `test_negative_units_rejected_with_reason`, `test_returns_feed_accepts_negative_units`, `test_r05_returns_cannot_reach_the_forecast` |
| R-06 | Forecast horizon is 8 weeks; retrain ends before 05:30 IST | `forecast_rules.verify_horizon`, `scheduler.JobRunner` | `test_r06_eight_consecutive_weeks`, `test_r06_a_six_week_forecast_is_caught`, `test_deadline_is_checked` |
| R-07 | Model used only if its holdout WAPE beats the baseline; decision logged | `report.decide`, `forecast_rules.verify_model_choice`, `decision_log` | `test_decide_r07`, `test_r07_valid_choices_pass`, `test_r07_violations`, `test_decision_log_appends_and_reads_back` |
| R-08 | No recommendation for discontinued SKUs | `lifecycle.discontinued_series`, `forecast_rules.verify_has_forecast` | `test_r08_discontinued_boundary`, `test_r08_stopped_series_get_no_forecast`, `test_no_order_when_stock_is_enough_or_no_forecast` |

## Acceptance tests (BRD section 18)

| ID | Scenario | Test in `tests/acceptance/test_acceptance.py` |
|----|----------|-----------------------------------------------|
| T-01 | Negative units rejected | `test_t01_negative_units_rejected` |
| T-02 | Safety stock calculation | `test_t02_safety_stock_calculation` |
| T-03 | Case pack rounding | `test_t03_case_pack_rounding` |
| T-04 | Approval threshold boundary | `test_t04_approval_threshold_boundary` |
| T-05 | Approval threshold above | `test_t05_approval_threshold_above` |
| T-06 | WAPE calculation | `test_t06_wape_calculation` |
| T-07 | New product flag | `test_t07_new_product_flag` |
| T-08 | Reject without reason | `test_t08_reject_without_reason` (workflow level: HTTP endpoint not built yet) |
| T-09 | Decision on a decided recommendation | `test_t09_decision_on_a_decided_recommendation` (workflow level: HTTP endpoint not built yet) |
| - | Whole sprint end to end | `test_end_to_end_demo` |
