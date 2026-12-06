"""Scheduled runs (F-10): weekly retrain and daily recommendations, in IST (TDD section 19).

    python -m app.jobs.scheduler --show          the schedule and the next run times
    python -m app.jobs.scheduler --simulate 3    a simulated 3 days, with a job log
    python -m app.jobs.scheduler --run           run forever (Ctrl+C to stop)
"""
import argparse
import logging
import threading
import time as time_module
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone, tzinfo
from itertools import islice
from typing import Callable, Dict, Iterator, List, Optional, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app import config

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class JobSpec:
    name: str
    hour: int
    minute: int
    weekday: Optional[int] = None            # 0 = Monday ... 6 = Sunday; None = every day
    must_finish_by: Optional[time] = None    # R-06: weekly retrain must end before 05:30 IST


WEEKLY_RETRAIN = JobSpec("weekly_retrain", 2, 0, weekday=6, must_finish_by=time(5, 30))
DAILY_RECOMMENDATIONS = JobSpec("daily_recommendations", 6, 0)
SCHEDULE = (WEEKLY_RETRAIN, DAILY_RECOMMENDATIONS)


class RunInProgress(Exception):
    """The same job is already running (the API turns this into HTTP 409)."""
    status_code = 409


def get_timezone(name: str = config.TIMEZONE) -> tzinfo:
    """The IANA zone, or fixed IST (UTC+05:30, no daylight saving) if the zone data is missing."""
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        if name in ("Asia/Kolkata", "Asia/Calcutta"):       # Windows without the tzdata package
            return timezone(timedelta(hours=5, minutes=30), "IST")
        raise


def run_times(spec: JobSpec, after: datetime, tz: Optional[tzinfo] = None) -> Iterator[datetime]:
    """A generator: yields every run time of spec later than `after`, for ever."""
    tz = tz or get_timezone()
    day = after.astimezone(tz).date()
    while True:
        if spec.weekday is None or day.weekday() == spec.weekday:
            candidate = datetime.combine(day, time(spec.hour, spec.minute), tzinfo=tz)
            if candidate > after:
                yield candidate
        day += timedelta(days=1)


def next_runs(spec: JobSpec, after: datetime, count: int, tz: Optional[tzinfo] = None) -> List[datetime]:
    """The next `count` run times, taken lazily from the generator with islice."""
    return list(islice(run_times(spec, after, tz), count))


@dataclass(frozen=True)
class JobRecord:
    job: str
    scheduled_for: datetime
    started_at: datetime
    seconds: float
    status: str            # success, failed or late
    message: str

    def line(self) -> str:
        return (f"{self.scheduled_for:%Y-%m-%d %H:%M} IST  {self.job:<22} {self.status:<8} "
                f"{self.seconds:6.1f}s  {self.message}")


class JobRunner:
    """Runs one job at a time per name, times it, checks R-06 and keeps the job log."""

    def __init__(self, tz: Optional[tzinfo] = None,
                 timer: Callable[[], float] = time_module.perf_counter):
        self._tz = tz or get_timezone()
        self._timer = timer
        self._lock = threading.Lock()
        self._running: set = set()
        self.records: List[JobRecord] = []

    def is_running(self, name: str) -> bool:
        return name in self._running

    def run(self, spec: JobSpec, task: Callable[[], str], scheduled_for: datetime,
            started_at: datetime) -> JobRecord:
        with self._lock:
            if spec.name in self._running:
                raise RunInProgress(f"{spec.name} is already running")
            self._running.add(spec.name)
        logger.info("%s started", spec.name)
        begin = self._timer()
        status, message = "success", ""
        try:
            message = task()
        except Exception as exc:                  # a failed job must not stop the scheduler
            status, message = "failed", f"{type(exc).__name__}: {exc}"
            logger.error("%s failed: %s", spec.name, message)
        finally:
            seconds = self._timer() - begin
            with self._lock:
                self._running.discard(spec.name)
        if spec.must_finish_by is not None and status == "success":
            deadline = datetime.combine(scheduled_for.astimezone(self._tz).date(),
                                        spec.must_finish_by, tzinfo=self._tz)
            if started_at + timedelta(seconds=seconds) > deadline:
                status = "late"
                message += f" (finished after {spec.must_finish_by:%H:%M} IST: R-06 broken)"
                logger.warning("%s was late", spec.name)
        record = JobRecord(spec.name, scheduled_for, started_at, seconds, status, message)
        self.records.append(record)
        logger.info("%s %s", spec.name, status)
        return record


class Scheduler:
    """Calls tick(now) to run whatever is due. Missed runs are run once, not repeated."""

    def __init__(self, specs: Sequence[JobSpec], tasks: Dict[str, Callable[[], str]],
                 start: datetime, runner: Optional[JobRunner] = None,
                 ready: Optional[Dict[str, Callable[[], bool]]] = None,
                 tz: Optional[tzinfo] = None):
        self._tz = tz or get_timezone()
        self._specs = {spec.name: spec for spec in specs}
        self._tasks = tasks
        self._ready = ready or {}
        self.runner = runner or JobRunner(self._tz)
        self._next = {name: next(run_times(spec, start, self._tz)) for name, spec in self._specs.items()}

    def next_due(self) -> datetime:
        return min(self._next.values())

    def tick(self, now: datetime) -> List[JobRecord]:
        done: List[JobRecord] = []
        for name in sorted(self._next, key=lambda n: self._next[n]):    # earliest first
            due = self._next[name]
            if due > now:
                continue
            check = self._ready.get(name)
            if check is not None and not check():
                logger.info("%s is due but its input is not ready; waiting", name)
                continue
            try:
                done.append(self.runner.run(self._specs[name], self._tasks[name], due, now))
            except RunInProgress:
                logger.warning("%s skipped: previous run still in progress", name)
            self._next[name] = next(run_times(self._specs[name], now, self._tz))
        return done

    def simulate(self, end: datetime) -> List[JobRecord]:
        """Jump from due time to due time up to `end` (no waiting) and return the job log."""
        log: List[JobRecord] = []
        while self.next_due() <= end:
            log.extend(self.tick(self.next_due()))
        return log

    def run_forever(self, poll_seconds: float = 30.0) -> None:
        logger.info("scheduler started; next run at %s", self.next_due())
        while True:
            for record in self.tick(datetime.now(self._tz)):
                logger.info(record.line())
            time_module.sleep(poll_seconds)


def main() -> None:
    from app.jobs.pipeline import ReplenishmentPipeline

    parser = argparse.ArgumentParser(description="F-10 scheduled runs")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--show", action="store_true", help="print the schedule and next runs")
    group.add_argument("--simulate", type=int, metavar="DAYS", help="simulate DAYS days from Sunday 2026-12-06")
    group.add_argument("--run", action="store_true", help="run until stopped")
    parser.add_argument("--data", default="data/sample")
    parser.add_argument("--models", default="models_store")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logging.getLogger("app.replenish.planner").setLevel(logging.ERROR)   # the job message counts skips
    tz = get_timezone()

    if args.show:
        now = datetime.now(tz)
        print(f"timezone: {config.TIMEZONE}   now: {now:%Y-%m-%d %H:%M}")
        for spec in SCHEDULE:
            when = "every Sunday" if spec.weekday == 6 else "every day"
            print(f"{spec.name}: {when} at {spec.hour:02d}:{spec.minute:02d}")
            for run in next_runs(spec, now, 3, tz):
                print(f"   next: {run:%a %Y-%m-%d %H:%M}")
        return

    pipeline = ReplenishmentPipeline(args.data, args.models,
                                     decision_log_path="logs/model_decisions.jsonl")
    tasks = {"weekly_retrain": pipeline.retrain_and_forecast,
             "daily_recommendations": pipeline.generate_recommendations}
    if args.simulate:
        start = datetime(2026, 12, 6, 0, 0, tzinfo=tz)
        scheduler = Scheduler(SCHEDULE, tasks, start, tz=tz)
        for record in scheduler.simulate(start + timedelta(days=args.simulate)):
            print(record.line())
    else:
        scheduler = Scheduler(SCHEDULE, tasks, datetime.now(tz), tz=tz)
        scheduler.run_forever()


if __name__ == "__main__":
    main()
