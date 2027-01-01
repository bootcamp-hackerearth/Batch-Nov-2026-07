import pytest

from app import create_app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    return create_app().test_client()


@pytest.mark.parametrize(
    "url", ["/dashboard", "/forecasts/new", "/forecasts", "/accuracy", "/recommendations"]
)
def test_pages_share_the_base_layout(client, url):
    html = client.get(url).get_data(as_text=True)
    for part in ("<header", "<nav", "<main", "<footer", "/static/js/layout.js"):
        assert part in html


def test_root_redirects_and_assets_load(client):
    assert client.get("/").headers["Location"].endswith("/dashboard")
    assert client.get("/nothing").status_code == 404
    for asset in ("css/style.css", "js/theme.js", "js/layout.js"):
        assert client.get(f"/static/{asset}").status_code == 200


def test_forecast_form_has_html5_validation(client):
    html = client.get("/forecasts/new").get_data(as_text=True)
    assert 'min="8" max="52" step="1" required' in html
    assert client.get("/login").status_code == 200
