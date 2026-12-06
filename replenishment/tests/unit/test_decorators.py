"""app/utils/decorators.py"""
import logging

import pytest

from app.utils.decorators import timed


def test_timed_returns_the_value_and_logs(caplog):
    @timed
    def add(a, b):
        """adds"""
        return a + b

    with caplog.at_level(logging.INFO, logger="app.utils.decorators"):
        assert add(2, 3) == 5
    assert "add took" in caplog.text and "ms" in caplog.text
    assert add.__name__ == "add" and add.__doc__ == "adds"                       # functools.wraps


def test_timed_logs_even_when_the_function_fails(caplog):
    @timed
    def boom():
        raise RuntimeError("x")

    with caplog.at_level(logging.INFO, logger="app.utils.decorators"):
        with pytest.raises(RuntimeError):
            boom()
    assert "boom took" in caplog.text                                            # the finally block ran
