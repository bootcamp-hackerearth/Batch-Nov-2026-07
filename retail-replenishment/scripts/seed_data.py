from datetime import date, timedelta
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.db_models.sku import SKU
from app.db_models.store import Store
from app.db_models.sales_weekly import SalesWeekly
from app.db_models.inventory_position import InventoryPosition

app = create_app()

with app.app_context():
    db.create_all()

    sku = db.session.get(SKU, "SKU-001")
    if sku is None:
        db.session.add(SKU(
            sku_id="SKU-001", category="Snacks", case_pack=6,
            moq=6, lead_time_days=5, unit_cost=Decimal("25.00")
        ))

    store = db.session.get(Store, "STORE-001")
    if store is None:
        db.session.add(Store(store_id="STORE-001", format="Supermarket", region="South"))

    db.session.commit()

    if InventoryPosition.query.filter_by(sku_id="SKU-001", store_id="STORE-001").first() is None:
        db.session.add(InventoryPosition(
            sku_id="SKU-001", store_id="STORE-001",
            on_hand=20, on_order=0, reserved=0
        ))

    start = date(2026, 1, 5)
    units = [70, 77, 63, 84, 75, 80, 68, 82]
    for index, quantity in enumerate(units):
        week = start + timedelta(weeks=index)
        exists = SalesWeekly.query.filter_by(
            sku_id="SKU-001", store_id="STORE-001", week_start=week
        ).first()
        if exists is None:
            db.session.add(SalesWeekly(
                sku_id="SKU-001", store_id="STORE-001",
                week_start=week, units=quantity,
                net_sales=Decimal(quantity * 25),
                promo_flag=index == 2, holiday_flag=index == 6
            ))

    db.session.commit()
    print("Sample data is ready.")
