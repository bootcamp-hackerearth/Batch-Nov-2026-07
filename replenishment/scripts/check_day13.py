"""Quick Day 13 checks: F-10 scheduled runs and the R-01 / R-02 / R-03 gate (plain asserts).

Needs the sample data:  python -m scripts.make_sample
"""
import dataclasses
import tempfile
import types
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import islice
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfoNotFoundError

from app.domain.sku import SKU
from app.jobs.pipeline import NoForecastAvailable, ReplenishmentPipeline
from app.jobs.scheduler import (
    DAILY_RECOMMENDATIONS, SCHEDULE, WEEKLY_RETRAIN, JobRunner, RunInProgress, Scheduler,
    get_timezone, next_runs, run_times,
)
from app.replenish.planner import PlannedOrder
from app.replenish.rule_checks import (
    ApprovalRuleViolation, OrderQuantityRuleViolation, ReplenishmentRuleError,
    SafetyStockRuleViolation, verify_order,
)
from app.replenish.rules import reorder_decision

tz = get_timezone()


def at(month, day, hour=0, minute=0):
    return datetime(2026, month, day, hour, minute, tzinfo=tz)


# --- the schedule is a generator ---
assert at(12, 6).utcoffset() == timedelta(hours=5, minutes=30)
with mock.patch("app.jobs.scheduler.ZoneInfo", side_effect=ZoneInfoNotFoundError("no tzdata")):
    fallback = get_timezone("Asia/Kolkata")           # Windows without the tzdata package
    assert datetime(2026, 12, 6, tzinfo=fallback).utcoffset() == timedelta(hours=5, minutes=30)
    try:
        get_timezone("Europe/Paris")
        raise SystemExit("an unknown zone must still fail")
    except ZoneInfoNotFoundError:
        pass
assert next_runs(WEEKLY_RETRAIN, at(12, 5, 12), 3) == [at(12, 6, 2), at(12, 13, 2), at(12, 20, 2)]
assert all(r.weekday() == 6 and (r.hour, r.minute) == (2, 0) for r in next_runs(WEEKLY_RETRAIN, at(12, 5), 10))
assert next_runs(WEEKLY_RETRAIN, at(12, 6, 1, 59), 1) == [at(12, 6, 2)]
assert next_runs(WEEKLY_RETRAIN, at(12, 6, 2), 1) == [at(12, 13, 2)]                # strictly later
assert next_runs(DAILY_RECOMMENDATIONS, at(12, 6, 5, 59), 1) == [at(12, 6, 6)]
assert next_runs(DAILY_RECOMMENDATIONS, at(12, 6, 6), 2) == [at(12, 7, 6), at(12, 8, 6)]
gen = run_times(DAILY_RECOMMENDATIONS, at(12, 6))
assert isinstance(gen, types.GeneratorType)
assert len(list(islice(gen, 1000))) == 1000                                          # never ends
print("run_times generator OK: Sundays 02:00 and every day 06:00 IST")

# --- JobRunner: success, failure, R-06 deadline, 409 ---
def fake_timer(*values):
    it = iter(values)
    return lambda: next(it)


runner = JobRunner(tz, timer=fake_timer(0, 3600))
rec = runner.run(WEEKLY_RETRAIN, lambda: "done", at(12, 6, 2), at(12, 6, 2))
assert rec.status == "success" and rec.seconds == 3600 and "weekly_retrain" in rec.line()

runner = JobRunner(tz, timer=fake_timer(0, 1800))                                    # ends exactly 05:30
assert runner.run(WEEKLY_RETRAIN, lambda: "done", at(12, 6, 2), at(12, 6, 5)).status == "success"
runner = JobRunner(tz, timer=fake_timer(0, 1801))                                    # one second late
late = runner.run(WEEKLY_RETRAIN, lambda: "done", at(12, 6, 2), at(12, 6, 5))
assert late.status == "late" and "R-06" in late.message
print("success and R-06 late detection OK")


def boom() -> str:
    raise ValueError("boom")


runner = JobRunner(tz)
failed = runner.run(DAILY_RECOMMENDATIONS, boom, at(12, 7, 6), at(12, 7, 6))
assert failed.status == "failed" and failed.message == "ValueError: boom"
assert not runner.is_running("daily_recommendations")

caught = []


def nested() -> str:
    try:
        runner.run(DAILY_RECOMMENDATIONS, lambda: "x", at(12, 7, 6), at(12, 7, 6))
    except RunInProgress as exc:
        caught.append(exc)
    return "outer finished"


assert runner.run(DAILY_RECOMMENDATIONS, nested, at(12, 8, 6), at(12, 8, 6)).status == "success"
assert len(caught) == 1 and caught[0].status_code == 409
assert runner.run(DAILY_RECOMMENDATIONS, lambda: "again", at(12, 9, 6), at(12, 9, 6)).status == "success"
print("failure handling and 409 for a run in progress OK")

# --- Scheduler over a week (stub tasks) ---
tasks = {"weekly_retrain": lambda: "ok", "daily_recommendations": lambda: "ok"}
sched = Scheduler(SCHEDULE, tasks, at(12, 5), tz=tz)
log = sched.simulate(at(12, 12, 23, 59))
assert len(log) == 9 and sum(r.job == "weekly_retrain" for r in log) == 1
assert [r.scheduled_for for r in log] == sorted(r.scheduled_for for r in log)
assert [r.job for r in log if r.scheduled_for.date() == at(12, 6).date()] == \
    ["weekly_retrain", "daily_recommendations"]                                      # retrain first
assert all((r.scheduled_for.hour, r.scheduled_for.minute) == (6, 0)
           for r in log if r.job == "daily_recommendations")
print("week simulation OK: 1 Sunday retrain, 8 daily runs")

# --- waits for the sales import; a missed tick runs once; a failure does not stop the others ---
flag = {"imported": False}
sched = Scheduler([DAILY_RECOMMENDATIONS], tasks, at(12, 7), ready={"daily_recommendations": lambda: flag["imported"]}, tz=tz)
assert sched.tick(at(12, 7, 6)) == [] and sched.next_due() == at(12, 7, 6)
flag["imported"] = True
assert len(sched.tick(at(12, 7, 6, 10))) == 1 and sched.next_due() == at(12, 8, 6)
print("waits for the daily sales import OK")

sched = Scheduler(SCHEDULE, tasks, at(12, 7), tz=tz)
assert len(sched.tick(at(12, 9, 10))) == 1 and sched.next_due() == at(12, 10, 6)     # not 3 runs
print("missed ticks run once OK")

bad = {"weekly_retrain": boom, "daily_recommendations": lambda: "ok"}
log = Scheduler(SCHEDULE, bad, at(12, 6), tz=tz).simulate(at(12, 6, 23, 59))
assert [(r.job, r.status) for r in log] == [("weekly_retrain", "failed"), ("daily_recommendations", "success")]
print("one failed job does not stop the next OK")

# --- R-01, R-02, R-03 gate ---
sku = SKU("S1", "Cat", 6, 12, 5, "45")
good = reorder_decision(412, 4.0, 5, 12, 6, 45, 20, 10)
assert good is not None and good.order_qty == 402
verify_order(PlannedOrder("S1", "ST1", good, (), 4.0), sku)                          # passes

wrong_z = reorder_decision(412, 4.0, 5, 12, 6, 45, 20, 10, z=1.5)
assert wrong_z is not None
try:
    verify_order(PlannedOrder("S1", "ST1", wrong_z, (), 4.0), sku)
    raise SystemExit("R-02 should be enforced")
except SafetyStockRuleViolation as exc:
    assert exc.rule_id == "R-02" and "1.65" in str(exc)

sku130 = SKU("S1", "Cat", 6, 12, 5, "130")
wrong_threshold = reorder_decision(412, 4.0, 5, 12, 6, 130, 20, 10, threshold=100000)
assert wrong_threshold is not None and wrong_threshold.status == "auto_approved"     # 52,260 INR
try:
    verify_order(PlannedOrder("S1", "ST1", wrong_threshold, (), 4.0), sku130)
    raise SystemExit("R-01 should be enforced")
except ApprovalRuleViolation as exc:
    assert exc.rule_id == "R-01" and "pending" in str(exc)

not_multiple = dataclasses.replace(good, order_qty=400, order_value=Decimal("18000.00"))
below_moq = dataclasses.replace(good, order_qty=6, order_value=Decimal("270.00"))
for broken in (not_multiple, below_moq):
    try:
        verify_order(PlannedOrder("S1", "ST1", broken, (), 4.0), sku)
        raise SystemExit("R-03 should be enforced")
    except ReplenishmentRuleError as exc:                                             # base class works
        assert isinstance(exc, OrderQuantityRuleViolation) and exc.rule_id == "R-03"
print("R-01, R-02 and R-03 enforced OK")

# --- the real pipeline on the sample data ---
with tempfile.TemporaryDirectory() as models:
    pipeline = ReplenishmentPipeline("data/sample", models)
    try:
        pipeline.generate_recommendations()
        raise SystemExit("recommendations need a forecast first")
    except NoForecastAvailable:
        pass
    message = pipeline.retrain_and_forecast()
    assert message.startswith("240 forecast rows")
    assert sorted(p.name for p in Path(models).iterdir()) == [
        "lgbm_Beverages.joblib", "lgbm_Dairy.joblib", "lgbm_Snacks.joblib"]
    first = pipeline.generate_recommendations()
    recs = pipeline.workflow.list_by_status()
    pending = len(pipeline.workflow.list_by_status("pending"))
    assert f"{len(recs)} recommendations ({pending} pending approval)" in first and "0 rule violations" in first
    assert all(len(r.drivers) == 3 for r in recs)
    second = pipeline.generate_recommendations()
    assert second.startswith("0 recommendations") and f"{len(recs)} already ordered" in second
    with mock.patch("app.jobs.pipeline.verify_order", side_effect=ApprovalRuleViolation("forced")):
        pipeline.retrain_and_forecast()                                              # new round
        blocked = pipeline.generate_recommendations()
    assert blocked.startswith("0 recommendations") and f"{len(recs)} rule violations" in blocked
print("pipeline OK:", first)
print("ALL DAY 13 CHECKS PASSED")
