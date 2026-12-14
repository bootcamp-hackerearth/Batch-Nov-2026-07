import pytest
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.db_models import SKU

def create_sample_sku():
    return SKU(
        sku_id="P001",
        category="Grocery",
        case_pack=10,
        moq=20,
        lead_time_days=5,
        unit_cost=60.00
    )

def test_create_sku(app):
    product = create_sample_sku()

    db.session.add(product)
    db.session.commit()

    saved_product = db.session.get(SKU, "P001")

    assert saved_product is not None
    assert saved_product.category == "Grocery"

def test_sku_to_dict(app):
    product = create_sample_sku()

    result = product.to_dict()

    assert result["sku_id"] == "P001"
    assert result["case_pack"] == 10
    assert result["unit_cost"] == 60.00

def test_sku_representation(app):
    product = create_sample_sku()

    assert repr(product) == "<SKU P001>"

@pytest.mark.parametrize(
    "field, value",
    [
        ("case_pack", 0),
        ("moq", -1),
        ("lead_time_days", 0),
        ("lead_time_days", 61),
        ("unit_cost", -10)
    ]
)
def test_invalid_sku_values(app, field, value):
    product = create_sample_sku()

    setattr(product, field, value)

    db.session.add(product)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()

def test_duplicate_sku(app):
    first_product = create_sample_sku()

    db.session.add(first_product)
    db.session.commit()

    db.session.expunge(first_product)

    second_product = create_sample_sku()

    db.session.add(second_product)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()