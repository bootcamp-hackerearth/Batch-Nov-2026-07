import pytest
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.db_models import Store

def create_sample_store():
    return Store(
        store_id="S001",
        format="flagship",
        region="Coimbatore"
    )

def test_create_store(app):
    store = create_sample_store()

    db.session.add(store)
    db.session.commit()

    saved_store = db.session.get(Store, "S001")

    assert saved_store is not None
    assert saved_store.region == "Coimbatore"

def test_store_to_dict(app):
    store = create_sample_store()

    result = store.to_dict()

    assert result["store_id"] == "S001"
    assert result["format"] == "flagship"

def test_store_representation(app):
    store = create_sample_store()

    assert repr(store) == "<Store S001>"

@pytest.mark.parametrize(
    "store_format",
    ["flagship", "standard", "express"]
)
def test_valid_store_formats(app, store_format):
    store = create_sample_store()
    store.format = store_format

    db.session.add(store)
    db.session.commit()

    assert store.format == store_format

def test_invalid_store_format(app):
    store = create_sample_store()
    store.format = "unknown"

    db.session.add(store)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()

def test_duplicate_store(app):
    store1 = create_sample_store()

    db.session.add(store1)
    db.session.commit()
    db.session.expunge(store1)

    store2 = create_sample_store()

    db.session.add(store2)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()