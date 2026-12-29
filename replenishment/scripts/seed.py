"""Create the SKU and store rows used by the sample CSV. Run: python -m scripts.seed"""
from app import create_app
from app.db.models import Sku, Store
from app.extensions import database

app = create_app()
with app.app_context():
    database.session.merge(Sku(sku_id="SKU001", category="Food", case_pack=6,
                               moq=0, lead_time_days=5, unit_cost=100))
    database.session.merge(Store(store_id="STORE_TEST", format="standard", region="South"))
    database.session.commit()
    print("Seeded SKU001 and STORE_TEST")
