
from app.extensions import db
from app.models import SKU, Store, Forecast

from test_replenishment_pipeline import (
    replenishment_app,
    generate_recommendation
)


def test_sku_lookup(replenishment_app):
    app, sku_id, _, _ = replenishment_app
    client = app.test_client()

    response = client.get("/api/v1/skus")

    assert response.status_code == 200

    assert any(
        item["sku_id"] == sku_id
        for item in response.get_json()
    )

    response = client.get(
        "/api/v1/skus",
        query_string={
            "search": sku_id,
            "category": "ReplenishmentTest"
        }
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 1
    assert response.get_json()[0]["sku_id"] == sku_id


def test_discontinued_sku_lookup(replenishment_app):
    app, sku_id, _, _ = replenishment_app

    sku = db.session.get(SKU, sku_id)
    sku.is_discontinued = True
    db.session.commit()

    response = app.test_client().get(
        "/api/v1/skus",
        query_string={"search": sku_id}
    )

    assert response.status_code == 200
    assert response.get_json() == []


def test_store_lookup(replenishment_app):
    app, _, store_id, _ = replenishment_app

    response = app.test_client().get(
        "/api/v1/stores",
        query_string={
            "search": store_id,
            "region": "South",
            "format": "standard"
        }
    )

    assert response.status_code == 200

    records = response.get_json()

    assert len(records) == 1
    assert records[0]["store_id"] == store_id
    assert records[0]["region"] == "South"


def test_category_lookup(replenishment_app):
    app, _, _, _ = replenishment_app

    response = app.test_client().get(
        "/api/v1/categories"
    )

    assert response.status_code == 200

    categories = response.get_json()

    assert "ReplenishmentTest" in categories
    assert len(categories) == len(set(categories))


def test_dashboard_summary(replenishment_app):
    app, _, _, _ = replenishment_app

    response = app.test_client().get(
        "/api/v1/dashboard/summary"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["total_skus"] == SKU.query.count()
    assert result["total_stores"] == Store.query.count()

    assert result["active_skus"] == SKU.query.filter_by(
        is_discontinued=False
    ).count()

    latest_run = result["latest_forecast_run"]

    assert latest_run is not None
    assert latest_run["status"] == "completed"

    assert result["latest_forecast_count"] == (
        Forecast.query.filter_by(
            run_id=latest_run["run_id"]
        ).count()
    )

    assert result["total_recommendations"] == (
        result["pending_recommendations"]
        + result["approved_recommendations"]
        + result["auto_approved_recommendations"]
        + result["rejected_recommendations"]
    )


def test_forecast_filters(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app
    client = app.test_client()

    params = {
        "sku_id": sku_id,
        "store_id": store_id
    }

    response = client.get(
        "/api/v1/forecasts",
        query_string=params
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 8

    response = client.get(
        "/api/v1/forecasts",
        query_string={
            **params,
            "model": "baseline",
            "provisional": "false"
        }
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 8

    for filters in [
        {"model": "lightgbm"},
        {"provisional": "true"}
    ]:
        response = client.get(
            "/api/v1/forecasts",
            query_string={**params, **filters}
        )

        assert response.status_code == 200
        assert response.get_json() == []

    for filters in [
        {"model": "invalid"},
        {"provisional": "invalid"}
    ]:
        response = client.get(
            "/api/v1/forecasts",
            query_string={**params, **filters}
        )

        assert response.status_code == 400


def test_recommendation_filters(replenishment_app):
    app, sku_id, store_id, _ = replenishment_app
    client = app.test_client()

    response = generate_recommendation(
        app, sku_id, store_id
    )

    assert response.status_code == 201

    rec_id = response.get_json()["rec_id"]

    params = {
        "sku_id": sku_id,
        "store_id": store_id
    }

    for status in ["pending", "all"]:
        response = client.get(
            "/api/v1/recommendations",
            query_string={
                **params,
                "status": status
            }
        )

        assert response.status_code == 200
        assert len(response.get_json()) == 1
        assert response.get_json()[0]["rec_id"] == rec_id

    for search in [
        sku_id,
        store_id,
        "Test Replenishment Product",
        "Test Replenishment Store"
    ]:
        response = client.get(
            "/api/v1/recommendations",
            query_string={
                **params,
                "status": "all",
                "search": search
            }
        )

        assert response.status_code == 200
        assert len(response.get_json()) == 1

    response = client.get(
        "/api/v1/recommendations",
        query_string={
            **params,
            "status": "approved"
        }
    )

    assert response.status_code == 200
    assert response.get_json() == []

    response = client.get(
        "/api/v1/recommendations?status=invalid"
    )

    assert response.status_code == 400
