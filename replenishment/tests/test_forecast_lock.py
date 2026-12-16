
import threading

from app import create_app
import app.routes as routes


def test_forecast_run_returns_409_when_another_run_is_active(monkeypatch):
    app = create_app()

    first_run_started = threading.Event()
    allow_first_run_to_finish = threading.Event()

    def slow_generate_forecasts(horizon_weeks):
        first_run_started.set()
        allow_first_run_to_finish.wait(timeout=10)
        return "test-run-id", 8

    monkeypatch.setattr(
        routes,
        "generate_forecasts",
        slow_generate_forecasts
    )

    responses = {}

    def first_request():
        with app.test_client() as client:
            responses["first"] = client.post(
                "/api/v1/forecasts/runs",
                json={"horizon_weeks": 8}
            )

    thread = threading.Thread(target=first_request)
    thread.start()

    assert first_run_started.wait(timeout=5)

    try:
        with app.test_client() as client:
            second_response = client.post(
                "/api/v1/forecasts/runs",
                json={"horizon_weeks": 8}
            )

        assert second_response.status_code == 409

    finally:
        allow_first_run_to_finish.set()
        thread.join(timeout=10)

    assert responses["first"].status_code == 200
