"""F-10: schedule generator, job runner and scheduler (BRD R-06)."""
import types
from datetime import datetime, time, timedelta
from itertools import islice
from unittest import mock
from zoneinfo import ZoneInfoNotFoundError

import pytest

from app.jobs import scheduler as scheduler_module
from app.jobs.scheduler import (
    DAILY_RECOMMENDATIONS, SCHEDULE, WEEKLY_RETRAIN, JobRecord, JobRunner, RunInProgress, Scheduler,
    get_timezone, next_runs, run_times,
)

TZ = get_timezone()


def at(month, day, hour=0, minute=0):
    return datetime(2026, month, day, hour, minute, tzinfo=TZ)


def fake_timer(*values):
    it = iter(values)
    return lambda: next(it)


TASKS = {"weekly_retrain": lambda: "ok", "daily_recommendations": lambda: "ok"}


def boom():
    raise ValueError("boom")


# ---------------------------------------------------------------- the generator
def test_timezone_is_ist():
    assert at(12, 6).utcoffset() == timedelta(hours=5, minutes=30)


def test_timezone_fallback_when_tzdata_is_missing():
    with mock.patch.object(scheduler_module, "ZoneInfo", side_effect=ZoneInfoNotFoundError("none")):
        assert datetime(2026, 12, 6, tzinfo=get_timezone("Asia/Kolkata")).utcoffset() == timedelta(hours=5, minutes=30)
        with pytest.raises(ZoneInfoNotFoundError):
            get_timezone("Europe/Paris")


@pytest.mark.parametrize("after, expected", [
    (at(12, 5, 12), [at(12, 6, 2), at(12, 13, 2), at(12, 20, 2)]),
    (at(12, 6, 1, 59), [at(12, 6, 2), at(12, 13, 2), at(12, 20, 2)]),
    (at(12, 6, 2), [at(12, 13, 2), at(12, 20, 2), at(12, 27, 2)]),          # strictly later
])
def test_weekly_runs_are_sundays_at_0200(after, expected):
    assert next_runs(WEEKLY_RETRAIN, after, 3) == expected


@pytest.mark.parametrize("after, expected", [
    (at(12, 6, 5, 59), [at(12, 6, 6), at(12, 7, 6)]),
    (at(12, 6, 6), [at(12, 7, 6), at(12, 8, 6)]),
])
def test_daily_runs_are_at_0600(after, expected):
    assert next_runs(DAILY_RECOMMENDATIONS, after, 2) == expected


def test_run_times_is_a_lazy_infinite_generator():
    gen = run_times(DAILY_RECOMMENDATIONS, at(12, 6))
    assert isinstance(gen, types.GeneratorType)
    assert len(list(islice(gen, 1000))) == 1000


# ---------------------------------------------------------------- JobRunner
def test_success_record_and_log_line():
    runner = JobRunner(TZ, timer=fake_timer(0, 3600))
    rec = runner.run(WEEKLY_RETRAIN, lambda: "done", at(12, 6, 2), at(12, 6, 2))
    assert isinstance(rec, JobRecord) and rec.status == "success" and rec.seconds == 3600
    assert "weekly_retrain" in rec.line() and "2026-12-06 02:00 IST" in rec.line()
    assert runner.records == [rec]


@pytest.mark.parametrize("seconds, status", [(1800, "success"), (1801, "late")])      # R-06: 05:30 deadline
def test_deadline_is_checked(seconds, status):
    runner = JobRunner(TZ, timer=fake_timer(0, seconds))
    rec = runner.run(WEEKLY_RETRAIN, lambda: "done", at(12, 6, 2), at(12, 6, 5))      # starts 05:00
    assert rec.status == status
    assert ("R-06" in rec.message) == (status == "late")


def test_failure_is_recorded_not_raised():
    runner = JobRunner(TZ)
    rec = runner.run(DAILY_RECOMMENDATIONS, boom, at(12, 7, 6), at(12, 7, 6))
    assert rec.status == "failed" and rec.message == "ValueError: boom"
    assert not runner.is_running("daily_recommendations")


def test_run_in_progress_is_409():
    runner, caught = JobRunner(TZ), []

    def nested():
        try:
            runner.run(DAILY_RECOMMENDATIONS, lambda: "x", at(12, 7, 6), at(12, 7, 6))
        except RunInProgress as exc:
            caught.append(exc)
        return "outer done"

    assert runner.run(DAILY_RECOMMENDATIONS, nested, at(12, 8, 6), at(12, 8, 6)).status == "success"
    assert len(caught) == 1 and caught[0].status_code == 409
    assert runner.run(DAILY_RECOMMENDATIONS, lambda: "again", at(12, 9, 6), at(12, 9, 6)).status == "success"


# ---------------------------------------------------------------- Scheduler
def test_a_week_of_runs():
    log = Scheduler(SCHEDULE, TASKS, at(12, 5), tz=TZ).simulate(at(12, 12, 23, 59))
    assert len(log) == 9 and sum(r.job == "weekly_retrain" for r in log) == 1
    assert [r.scheduled_for for r in log] == sorted(r.scheduled_for for r in log)
    assert [r.job for r in log if r.scheduled_for.date() == at(12, 6).date()] == [
        "weekly_retrain", "daily_recommendations"]                              # retrain before recommendations


def test_waits_for_the_sales_import():
    flag = {"done": False}
    sched = Scheduler([DAILY_RECOMMENDATIONS], TASKS, at(12, 7), ready={"daily_recommendations": lambda: flag["done"]}, tz=TZ)
    assert sched.tick(at(12, 7, 6)) == [] and sched.next_due() == at(12, 7, 6)
    flag["done"] = True
    assert len(sched.tick(at(12, 7, 6, 10))) == 1 and sched.next_due() == at(12, 8, 6)


def test_missed_ticks_run_once():
    sched = Scheduler(SCHEDULE, TASKS, at(12, 7), tz=TZ)
    assert len(sched.tick(at(12, 9, 10))) == 1 and sched.next_due() == at(12, 10, 6)


def test_a_failed_job_does_not_stop_the_next_one():
    tasks = {"weekly_retrain": boom, "daily_recommendations": lambda: "ok"}
    log = Scheduler(SCHEDULE, tasks, at(12, 6), tz=TZ).simulate(at(12, 6, 23, 59))
    assert [(r.job, r.status) for r in log] == [("weekly_retrain", "failed"), ("daily_recommendations", "success")]


def test_a_job_already_running_is_skipped():
    runner = JobRunner(TZ)
    sched = Scheduler([DAILY_RECOMMENDATIONS], TASKS, at(12, 7), runner=runner, tz=TZ)
    runner._running.add("daily_recommendations")
    assert sched.tick(at(12, 7, 6)) == [] and sched.next_due() == at(12, 8, 6)


def test_command_line_show(capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["scheduler", "--show"])
    scheduler_module.main()
    out = capsys.readouterr().out
    assert "weekly_retrain: every Sunday at 02:00" in out and "daily_recommendations: every day at 06:00" in out
    assert out.count("next:") == 6


def test_schedule_definitions():
    assert (WEEKLY_RETRAIN.weekday, WEEKLY_RETRAIN.hour, WEEKLY_RETRAIN.minute) == (6, 2, 0)
    assert WEEKLY_RETRAIN.must_finish_by == time(5, 30)
    assert (DAILY_RECOMMENDATIONS.weekday, DAILY_RECOMMENDATIONS.hour) == (None, 6)
