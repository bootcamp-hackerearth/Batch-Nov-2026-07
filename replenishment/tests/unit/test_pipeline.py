"""The scheduled work: retrain and forecast, then recommendations, with every rule checked."""
from unittest import mock

import pytest

from app.accuracy.decision_log import DecisionLog
from app.jobs.pipeline import NoForecastAvailable, ReplenishmentPipeline
from app.replenish.rule_checks import ApprovalRuleViolation, DiscontinuedSkuViolation, HorizonRuleViolation

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def trained(sample_dir, tmp_path_factory):
    base = tmp_path_factory.mktemp("pipeline")
    pipeline = ReplenishmentPipeline(str(sample_dir), str(base / "models"), str(base / "decisions.jsonl"))
    return pipeline, pipeline.retrain_and_forecast(), base


def test_recommendations_need_a_forecast_first(sample_dir):
    with pytest.raises(NoForecastAvailable):
        ReplenishmentPipeline(str(sample_dir), None).generate_recommendations()


def test_retrain_forecasts_and_saves(trained):
    pipeline, message, base = trained
    assert message.startswith("240 forecast rows") and "Beverages" in message
    assert sorted(p.name for p in (base / "models").iterdir()) == [
        "lgbm_Beverages.joblib", "lgbm_Dairy.joblib", "lgbm_Snacks.joblib"]
    assert len(DecisionLog(base / "decisions.jsonl").read()) == 3                    # R-07 logged
    assert set(pipeline.accuracy) == {"Beverages", "Dairy", "Snacks"}


def test_daily_run_creates_recommendations_then_skips_them(sample_dir, tmp_path):
    pipeline = ReplenishmentPipeline(str(sample_dir), None)
    pipeline.retrain_and_forecast()
    first = pipeline.generate_recommendations()
    recs = pipeline.workflow.list_by_status()
    pending = len(pipeline.workflow.list_by_status("pending"))
    assert f"{len(recs)} recommendations ({pending} pending approval)" in first
    assert "0 rule violations" in first and "4 skipped" in first
    assert len(recs) == 20 and all(len(r.drivers) == 3 for r in recs)
    second = pipeline.generate_recommendations()
    assert second.startswith("0 recommendations") and "20 already ordered" in second
    pipeline.retrain_and_forecast()                                                 # a new round
    assert pipeline.generate_recommendations().startswith("20 recommendations")


def test_a_failing_check_keeps_the_previous_forecast(trained):
    pipeline, _, base = trained
    before = pipeline._forecasts
    with mock.patch("app.jobs.pipeline.verify_horizon", side_effect=HorizonRuleViolation("forced")):
        with pytest.raises(HorizonRuleViolation):
            pipeline.retrain_and_forecast()
    assert pipeline._forecasts is before
    assert len(DecisionLog(base / "decisions.jsonl").read()) == 3                   # nothing logged for the bad run


@pytest.mark.parametrize("patched, error", [("verify_order", ApprovalRuleViolation),
                                            ("verify_has_forecast", DiscontinuedSkuViolation)])
def test_rule_violations_block_recommendations(sample_dir, patched, error):
    pipeline = ReplenishmentPipeline(str(sample_dir), None)
    pipeline.retrain_and_forecast()
    with mock.patch(f"app.jobs.pipeline.{patched}", side_effect=error("forced")):
        message = pipeline.generate_recommendations()
    assert message.startswith("0 recommendations") and "20 rule violations" in message
    assert pipeline.workflow.list_by_status() == []
