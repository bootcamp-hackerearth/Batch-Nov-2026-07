import pytest

from app.extensions import db

from app.db_models import (
    SKU,
    Store,
    Inventory,
    ReplenishmentRec,
    PurchaseOrder
)

from app.replenish.generator import (
    get_active_recommendation_keys
)


@pytest.fixture
def order_data(app):

    sku = SKU(
        sku_id="P001",
        product_name="Test Rice",
        category="Grocery",
        case_pack=12,
        moq=24,
        lead_time_days=7,
        unit_cost=50
    )

    store = Store(
        store_id="S001",
        format="standard",
        region="Chennai"
    )

    db.session.add_all([sku, store])
    db.session.flush()

    inventory = Inventory(
        sku_id="P001",
        store_id="S001",
        on_hand=100,
        on_order=50
    )

    recommendation = ReplenishmentRec(
        sku_id="P001",
        store_id="S001",
        reorder_point=270,
        safety_stock=30,
        order_qty=120,
        order_value=6000,
        status="auto_approved",
        drivers=["Low inventory"]
    )

    db.session.add_all([
        inventory,
        recommendation
    ])

    db.session.commit()

    return recommendation.rec_id


def inventory_record():
    return db.session.get(
        Inventory,
        ("P001", "S001")
    )


def create_order(client, rec_id):
    return client.post(
        "/api/v1/orders",
        json={"rec_id": rec_id}
    )


def test_inventory_api(client, order_data):
    response = client.get(
        "/api/v1/inventory"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert len(data) == 1
    assert data[0]["on_hand"] == 100
    assert data[0]["on_order"] == 50
    assert data[0]["inventory_position"] == 150


def test_inventory_filter(client, order_data):
    response = client.get(
        "/api/v1/inventory?sku_id=P999"
    )

    assert response.status_code == 200
    assert response.get_json() == []


def test_place_order(client, order_data):
    response = create_order(
        client, order_data
    )

    assert response.status_code == 201

    data = response.get_json()

    assert data["order"]["status"] == "placed"
    assert data["order"]["order_qty"] == 120

    assert data["inventory"]["on_hand"] == 100
    assert data["inventory"]["on_order"] == 170
    assert data["inventory"]["inventory_position"] == 270

    assert PurchaseOrder.query.count() == 1


def test_duplicate_order(client, order_data):
    assert create_order(
        client, order_data
    ).status_code == 201

    assert create_order(
        client, order_data
    ).status_code == 409

    assert PurchaseOrder.query.count() == 1
    assert inventory_record().on_order == 170


@pytest.mark.parametrize(
    "status",
    ["pending", "rejected"]
)
def test_unapproved_order(
    client, order_data, status
):
    recommendation = db.session.get(
        ReplenishmentRec,
        order_data
    )

    recommendation.status = status
    db.session.commit()

    response = create_order(
        client, order_data
    )

    assert response.status_code == 409
    assert PurchaseOrder.query.count() == 0
    assert inventory_record().on_order == 50


def test_manually_approved_order(
    client, order_data
):
    recommendation = db.session.get(
        ReplenishmentRec,
        order_data
    )

    recommendation.status = "approved"
    db.session.commit()

    assert create_order(
        client, order_data
    ).status_code == 201


def test_receive_order(client, order_data):
    response = create_order(
        client, order_data
    )

    order_id = response.get_json()[
        "order"
    ]["order_id"]

    response = client.post(
        f"/api/v1/orders/{order_id}/receive"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["order"]["status"] == "received"
    assert data["order"]["received_at"] is not None

    assert data["inventory"]["on_hand"] == 220
    assert data["inventory"]["on_order"] == 50
    assert data["inventory"]["inventory_position"] == 270


def test_duplicate_receipt(client, order_data):
    response = create_order(
        client, order_data
    )

    order_id = response.get_json()[
        "order"
    ]["order_id"]

    url = f"/api/v1/orders/{order_id}/receive"

    assert client.post(url).status_code == 200
    assert client.post(url).status_code == 409

    assert inventory_record().on_hand == 220
    assert inventory_record().on_order == 50


def test_insufficient_incoming_inventory(
    client, order_data
):
    response = create_order(
        client, order_data
    )

    order_id = response.get_json()[
        "order"
    ]["order_id"]

    inventory_record().on_order = 10
    db.session.commit()

    response = client.post(
        f"/api/v1/orders/{order_id}/receive"
    )

    assert response.status_code == 409

    assert inventory_record().on_hand == 100
    assert inventory_record().on_order == 10

    order = db.session.get(
        PurchaseOrder,
        order_id
    )

    assert order.status == "placed"


def test_unknown_recommendation(client):
    response = create_order(
        client, "unknown"
    )

    assert response.status_code == 404


def test_unknown_order(client):
    response = client.post(
        "/api/v1/orders/unknown/receive"
    )

    assert response.status_code == 404


def test_missing_recommendation_id(client):
    response = client.post(
        "/api/v1/orders",
        json={}
    )

    assert response.status_code == 400


def test_order_status_filter(
    client, order_data
):
    create_order(client, order_data)

    response = client.get(
        "/api/v1/orders?status=placed"
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 1

    response = client.get(
        "/api/v1/orders?status=received"
    )

    assert response.get_json() == []


def test_invalid_order_status(client):
    response = client.get(
        "/api/v1/orders?status=invalid"
    )

    assert response.status_code == 400


def test_active_recommendation_before_order(
    order_data
):
    assert (
        "P001", "S001"
    ) in get_active_recommendation_keys()


def test_active_recommendation_after_order(
    client, order_data
):
    create_order(client, order_data)

    assert (
        "P001", "S001"
    ) not in get_active_recommendation_keys()


def test_active_recommendation_after_receipt(
    client, order_data
):
    response = create_order(
        client, order_data
    )

    order_id = response.get_json()[
        "order"
    ]["order_id"]

    client.post(
        f"/api/v1/orders/{order_id}/receive"
    )

    assert (
        "P001", "S001"
    ) not in get_active_recommendation_keys()


def test_rejected_recommendation_not_active(
    order_data
):
    recommendation = db.session.get(
        ReplenishmentRec,
        order_data
    )

    recommendation.status = "rejected"
    db.session.commit()

    assert (
        "P001", "S001"
    ) not in get_active_recommendation_keys()


def test_order_transaction_rollback(
    client, order_data, monkeypatch
):
    original_commit = db.session.commit

    def failing_commit():
        raise RuntimeError(
            "Simulated database failure"
        )

    monkeypatch.setattr(
        db.session,
        "commit",
        failing_commit
    )

    from app.orders.service import place_order

    with pytest.raises(
        RuntimeError,
        match="Simulated database failure"
    ):
        place_order(order_data)

    monkeypatch.setattr(
        db.session,
        "commit",
        original_commit
    )

    assert PurchaseOrder.query.count() == 0
    assert inventory_record().on_hand == 100
    assert inventory_record().on_order == 50