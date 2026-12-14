def test_home_status(client):
    response = client.get("/")

    assert response.status_code == 200

def test_home_response(client):
    response = client.get("/")
    data = response.get_json()

    assert data["pod"] == "07"
    assert data["sprint"] == 2
    assert data["status"] == "running"

def test_unknown_route(client):
    response = client.get("/unknown")

    assert response.status_code == 404