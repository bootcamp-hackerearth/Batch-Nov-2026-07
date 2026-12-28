def test_products(client):
    response = client.get("/api/v1/products")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)


def test_stores(client):
    response = client.get("/api/v1/stores")

    assert response.status_code == 200


def test_dashboard(client):
    response = client.get("/api/v1/dashboard")

    assert response.status_code == 200
    assert "products" in response.get_json()
    assert "total_revenue" in response.get_json()


def test_sales(client):
    response = client.get("/api/v1/sales")

    assert response.status_code == 200
    assert "items" in response.get_json()


def test_invalid_pagination(client):
    response = client.get(
        "/api/v1/sales?per_page=200"
    )

    assert response.status_code == 400


def test_unknown_run(client):
    response = client.get(
        "/api/v1/forecasts/runs/unknown"
    )

    assert response.status_code == 404


def test_approvals(client):
    response = client.get("/api/v1/approvals")

    assert response.status_code == 200


def test_accuracy_without_history(client):
    response = client.get(
        "/api/v1/accuracy/holdout"
    )

    assert response.status_code == 422