"""Command-line entry points: importer, accuracy report and scheduler."""
import logging
import runpy
from unittest import mock

import pytest

from app.accuracy import report as report_module
from app.jobs import scheduler as scheduler_module
from app.jobs.scheduler import Scheduler, get_timezone, DAILY_RECOMMENDATIONS


@pytest.fixture(autouse=True)
def restore_logger_levels():
    """The scheduler command quiets the planner logger on purpose; undo it after each test."""
    names = ("app.replenish.planner", "app.jobs.scheduler")
    levels = {name: logging.getLogger(name).level for name in names}
    yield
    for name, level in levels.items():
        logging.getLogger(name).setLevel(level)


@pytest.mark.filterwarnings("ignore::RuntimeWarning")
def test_importer_runs_as_a_script(tmp_path, capsys, monkeypatch):
    path = tmp_path / "s.csv"
    path.write_text("sku_id,store_id,sale_date,units,net_sales\nS1,ST01,2026-11-30,5,250.00\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["importer", str(path)])
    runpy.run_module("app.ingest.importer", run_name="__main__")
    assert "'rows_loaded': 1" in capsys.readouterr().out


@pytest.mark.slow
def test_accuracy_report_command(sample_dir, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["report", "--data", str(sample_dir), "--models", str(tmp_path)])
    report_module.main()
    out = capsys.readouterr().out
    assert "baseline WAPE" in out
    for line in ("Beverages", "Dairy", "Snacks"):
        assert line in out
    assert len(list(tmp_path.iterdir())) == 3


@pytest.mark.slow
def test_scheduler_simulate_command(sample_dir, tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)                                    # the decision log goes to ./logs
    monkeypatch.setattr("sys.argv", ["scheduler", "--simulate", "2", "--data", str(sample_dir),
                                     "--models", str(tmp_path / "models")])
    scheduler_module.main()
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3 and "weekly_retrain" in lines[0] and "240 forecast rows" in lines[0]
    assert all("success" in line for line in lines)
    assert (tmp_path / "logs" / "model_decisions.jsonl").exists()


def test_scheduler_run_command_starts_the_loop(sample_dir, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["scheduler", "--run", "--data", str(sample_dir)])
    with mock.patch.object(Scheduler, "run_forever") as loop:
        scheduler_module.main()
    loop.assert_called_once()


def test_run_forever_ticks_then_sleeps(caplog):
    tz = get_timezone()
    sched = Scheduler([DAILY_RECOMMENDATIONS], {"daily_recommendations": lambda: "ok"},
                      scheduler_module.datetime.now(tz), tz=tz)
    with mock.patch.object(scheduler_module.time_module, "sleep", side_effect=KeyboardInterrupt) as sleep:
        with pytest.raises(KeyboardInterrupt):
            sched.run_forever(poll_seconds=5)
    sleep.assert_called_once_with(5)
