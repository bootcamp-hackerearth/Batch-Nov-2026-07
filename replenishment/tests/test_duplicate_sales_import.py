import io
from uuid import uuid4
from decimal import Decimal
from datetime import date

from app import create_app
from app.extensions import db
from app.models import SKU, Store, SalesWeekly, SalesImport


def test_duplicate_csv_import_blocked():
    app = create_app()
    suffix = uuid4().hex[:8]
    sku_id = f"DUP{suffix}"
    store_id = f"DUP{suffix}"

    csv_content = (
        "sku_id,store_id,sale_date,units,net_sales\n"
        f"{sku_id},{store_id},2026-12-07,10,100.00\n"
    )

    with app.app_context():
        try:
            db.session.add_all([
                SKU(
                    sku_id=sku_id,
                    category="DUP_TEST",
                    case_pack=1,
                    moq=0,
                    lead_time_days=5,
                    unit_cost=Decimal("10.00")
                ),
                Store(
                    store_id=store_id,
                    format="test",
                    region="test"
                )
            ])
            db.session.commit()

            with app.test_client() as client:
                first = client.post(
                    "/api/v1/sales/import",
                    data={"file": (
                        io.BytesIO(csv_content.encode("utf-8")),
                        "first.csv"
                    )},
                    content_type="multipart/form-data"
                )

                second = client.post(
                    "/api/v1/sales/import",
                    data={"file": (
                        io.BytesIO(csv_content.encode("utf-8")),
                        "renamed.csv"
                    )},
                    content_type="multipart/form-data"
                )

            assert first.status_code == 200
            assert second.status_code == 409

            sales = db.session.get(
                SalesWeekly,
                (sku_id, store_id, date(2026, 12, 7))
            )
            assert sales.units == 10
            assert Decimal(str(sales.net_sales)) == Decimal("100.00")

            assert SalesImport.query.count() >= 1

        finally:
            SalesWeekly.query.filter_by(
                sku_id=sku_id, store_id=store_id
            ).delete(synchronize_session=False)

            SKU.query.filter_by(sku_id=sku_id).delete()
            Store.query.filter_by(store_id=store_id).delete()

            db.session.query(SalesImport).filter_by(
                file_hash=__import__("hashlib").sha256(
                    csv_content.encode("utf-8")
                ).hexdigest()
            ).delete()

            db.session.commit()
