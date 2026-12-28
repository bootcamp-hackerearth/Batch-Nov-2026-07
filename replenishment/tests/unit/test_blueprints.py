def test_blueprints_registered(app):
    expected = {
        "main",
        "sales",
        "forecasts",
        "accuracy",
        "recommendations",
        "frontend"
    }

    assert expected == set(app.blueprints.keys())

def test_home_blueprint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.get_json()["status"] == "running"