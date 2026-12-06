"""F-05: WAPE, the acceptance rule (R-07) and the decision log."""
from datetime import datetime, timezone

import pytest

from app.accuracy.decision_log import DecisionLog
from app.accuracy.report import decide
from app.accuracy.wape import wape


@pytest.mark.parametrize("actuals, forecasts, expected", [
    ([10, 12], [9, 15], 18.2),                           # T-06
    ([10, 10], [10, 10], 0.0),
    ([5], [0], 100.0),
    ([0, 0], [1, 2], None),                              # undefined: sum of actuals is 0
])
def test_wape(actuals, forecasts, expected):
    assert wape(actuals, forecasts) == expected


def test_wape_unrounded_and_digits():
    assert abs(wape([10, 12], [9, 15], digits=None) - 18.181818) < 1e-4
    assert wape([10, 12], [9, 15], digits=2) == 18.18


@pytest.mark.parametrize("actuals, forecasts", [([1, 2], [1]), ([], [])])
def test_wape_rejects_bad_input(actuals, forecasts):
    with pytest.raises(ValueError):
        wape(actuals, forecasts)


@pytest.mark.parametrize("baseline, model, accepted", [
    (20.0, 15.0, True), (15.0, 15.0, False), (10.0, 15.0, False), (None, 10.0, False), (10.0, None, False)])
def test_decide_r07(baseline, model, accepted):
    assert decide(baseline, model) is accepted


def test_decision_log_appends_and_reads_back(tmp_path):
    log = DecisionLog(tmp_path / "logs" / "decisions.jsonl")
    assert log.read() == []
    when = datetime(2026, 12, 6, 2, 0, tzinfo=timezone.utc)
    report = {"Dairy": {"baseline_wape": 27.0, "model_wape": 22.8, "accepted": True},
              "Snacks": {"baseline_wape": 10.0, "model_wape": 12.0, "accepted": False}}
    assert log.record(report, when) == 2
    assert log.record(report) == 2
    entries = log.read()
    assert len(entries) == 4
    assert entries[0] == {"run_at": when.isoformat(), "category": "Dairy", "baseline_wape": 27.0,
                          "model_wape": 22.8, "accepted": True, "used": "lgbm_Dairy"}
    assert entries[1]["used"] == "baseline"
