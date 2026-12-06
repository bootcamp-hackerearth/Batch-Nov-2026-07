"""app/config.py: the six settings and their TDD section 19 defaults."""
import importlib

import pytest

from app import config

NAMES = ("DATABASE_URL", "FORECAST_HORIZON_WEEKS", "SERVICE_LEVEL_Z", "APPROVAL_THRESHOLD_INR",
         "MIN_HISTORY_WEEKS", "TIMEZONE")


def reload_config(monkeypatch, **env):
    for name in NAMES:
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    try:
        import dotenv
        monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: False)   # ignore a local .env
    except ImportError:
        pass
    return importlib.reload(config)


def test_defaults_match_the_tdd(monkeypatch):
    try:
        cfg = reload_config(monkeypatch)
        assert cfg.DATABASE_URL == "postgresql://localhost/replen"
        assert cfg.FORECAST_HORIZON_WEEKS == 8
        assert cfg.SERVICE_LEVEL_Z == 1.65
        assert cfg.APPROVAL_THRESHOLD_INR == 50000
        assert cfg.MIN_HISTORY_WEEKS == 8
        assert cfg.TIMEZONE == "Asia/Kolkata"
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_environment_overrides_defaults(monkeypatch):
    try:
        cfg = reload_config(monkeypatch, FORECAST_HORIZON_WEEKS="6", SERVICE_LEVEL_Z="1.28",
                            APPROVAL_THRESHOLD_INR="1000", TIMEZONE="UTC")
        assert (cfg.FORECAST_HORIZON_WEEKS, cfg.SERVICE_LEVEL_Z) == (6, 1.28)
        assert (cfg.APPROVAL_THRESHOLD_INR, cfg.TIMEZONE) == (1000, "UTC")
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_a_bad_number_fails_loudly(monkeypatch):
    try:
        with pytest.raises(ValueError):
            reload_config(monkeypatch, FORECAST_HORIZON_WEEKS="eight")
    finally:
        monkeypatch.undo()
        importlib.reload(config)
