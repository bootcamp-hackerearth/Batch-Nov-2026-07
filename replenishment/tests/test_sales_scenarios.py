
import io
from uuid import uuid4
from datetime import date
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import SKU, Store, SalesWeekly


def test_s01_valid_sales_csv_import():
    app = create_app()

    suffix = uuid4().hex[:8]
    sku_id = f"S01{suffix}"
    store_id = f"S01{suffix}"
    week_start = date(2026, 12, 7)

    with app.app_context():
        try:
            db.session.add_all([
                SKU(
                    sku_id=sku_id,
                    category="S01_TEST",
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

            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},{store_id},2026-12-07,10,100.00\n"
            )

            with app.test_client() as client:
                response = client.post(
                    "/api/v1/sales/import",
                    data={
                        "file": (
                            io.BytesIO(csv_content.encode("utf-8")),
                            "valid_sales.csv"
                        )
                    },
                    content_type="multipart/form-data"
                )

            assert response.status_code == 200

            result = response.get_json()
            assert result["rows_loaded"] == 1
            assert result["rejected_rows"] == []

            sales = db.session.get(
                SalesWeekly,
                (sku_id, store_id, week_start)
            )

            assert sales is not None
            assert sales.units == 10
            assert Decimal(str(sales.net_sales)) == Decimal("100.00")

        finally:
            SalesWeekly.query.filter_by(
                sku_id=sku_id,
                store_id=store_id
            ).delete(synchronize_session=False)

            SKU.query.filter_by(sku_id=sku_id).delete(
                synchronize_session=False
            )
            Store.query.filter_by(store_id=store_id).delete(
                synchronize_session=False
            )
            db.session.commit()


def test_s02_missing_csv_file():
    app = create_app()

    with app.test_client() as client:
        response = client.post(
            "/api/v1/sales/import",
            data={},
            content_type="multipart/form-data"
        )

    assert response.status_code == 400
    assert response.get_json()["error"] == "CSV file is required"


def test_s03_empty_file_selection():
    app = create_app()

    with app.test_client() as client:
        response = client.post(
            "/api/v1/sales/import",
            data={
                "file": (io.BytesIO(b""), "")
            },
            content_type="multipart/form-data"
        )

    assert response.status_code == 400
    assert response.get_json()["error"] == "CSV file is required"


def test_s04_invalid_csv_headers():
    app = create_app()

    csv_content = (
        "product,quantity,amount\n"
        "Rice,10,100\n"
    )

    with app.test_client() as client:
        response = client.post(
            "/api/v1/sales/import",
            data={
                "file": (
                    io.BytesIO(csv_content.encode("utf-8")),
                    "invalid_headers.csv"
                )
            },
            content_type="multipart/form-data"
        )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid CSV columns"
def test_s05_unknown_sku():
    app = create_app()

    suffix = uuid4().hex[:8]
    store_id = f"S05{suffix}"

    with app.app_context():
        try:
            db.session.add(
                Store(
                    store_id=store_id,
                    format="test",
                    region="test"
                )
            )
            db.session.commit()

            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"UNKNOWN{suffix},{store_id},2026-12-07,10,100.00\n"
            )

            with app.test_client() as client:
                response = client.post(
                    "/api/v1/sales/import",
                    data={
                        "file": (
                            io.BytesIO(csv_content.encode("utf-8")),
                            "unknown_sku.csv"
                        )
                    },
                    content_type="multipart/form-data"
                )

            assert response.status_code == 200
            result = response.get_json()
            assert result["rows_loaded"] == 0
            assert len(result["rejected_rows"]) == 1

        finally:
            Store.query.filter_by(store_id=store_id).delete()
            db.session.commit()

def _create_sales_fixture(prefix):
    suffix = uuid4().hex[:8]
    sku_id = f"{prefix}{suffix}"
    store_id = f"{prefix}{suffix}"

    db.session.add_all([
        SKU(
            sku_id=sku_id,
            category=f"{prefix}_TEST",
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

    return sku_id, store_id


def _cleanup_sales_fixture(sku_id, store_id):
    SalesWeekly.query.filter_by(
        sku_id=sku_id,
        store_id=store_id
    ).delete(synchronize_session=False)

    SKU.query.filter_by(sku_id=sku_id).delete(
        synchronize_session=False
    )
    Store.query.filter_by(store_id=store_id).delete(
        synchronize_session=False
    )
    db.session.commit()


def _import_sales_csv(app, csv_content, filename="test.csv"):
    with app.test_client() as client:
        return client.post(
            "/api/v1/sales/import",
            data={
                "file": (
                    io.BytesIO(csv_content.encode("utf-8")),
                    filename
                )
            },
            content_type="multipart/form-data"
        )


def test_s06_unknown_store():
    app = create_app()
    sku_id = None

    with app.app_context():
        try:
            suffix = uuid4().hex[:8]
            sku_id = f"S06{suffix}"

            db.session.add(SKU(
                sku_id=sku_id,
                category="S06_TEST",
                case_pack=1,
                moq=0,
                lead_time_days=5,
                unit_cost=Decimal("10.00")
            ))
            db.session.commit()

            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},UNKNOWN{suffix},2026-12-07,10,100.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            assert response.get_json()["rows_loaded"] == 0
            assert len(response.get_json()["rejected_rows"]) == 1

        finally:
            if sku_id:
                SKU.query.filter_by(sku_id=sku_id).delete()
                db.session.commit()


def test_s07_invalid_date():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S07")

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},{store_id},invalid-date,10,100.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            assert response.get_json()["rows_loaded"] == 0
            assert len(response.get_json()["rejected_rows"]) == 1

        finally:
            _cleanup_sales_fixture(sku_id, store_id)


def test_s08_negative_units():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S08")

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},{store_id},2026-12-07,-10,100.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            assert response.get_json()["rows_loaded"] == 0
            assert len(response.get_json()["rejected_rows"]) == 1

        finally:
            _cleanup_sales_fixture(sku_id, store_id)


def test_s09_negative_net_sales():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S09")

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},{store_id},2026-12-07,10,-100.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            assert response.get_json()["rows_loaded"] == 0
            assert len(response.get_json()["rejected_rows"]) == 1

        finally:
            _cleanup_sales_fixture(sku_id, store_id)


def test_s10_mixed_valid_invalid_rows():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S10")

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},{store_id},2026-12-07,10,100.00\n"
                f"{sku_id},{store_id},2026-12-08,-5,50.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            result = response.get_json()

            assert result["rows_loaded"] == 1
            assert len(result["rejected_rows"]) == 1

        finally:
            _cleanup_sales_fixture(sku_id, store_id)


def test_s11_missing_sku():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S11")

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f",{store_id},2026-12-07,10,100.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            assert response.get_json()["rows_loaded"] == 0
            assert len(response.get_json()["rejected_rows"]) == 1

        finally:
            _cleanup_sales_fixture(sku_id, store_id)


def test_s12_missing_store():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S12")

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},,2026-12-07,10,100.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            assert response.get_json()["rows_loaded"] == 0
            assert len(response.get_json()["rejected_rows"]) == 1

        finally:
            _cleanup_sales_fixture(sku_id, store_id)


def test_s13_nonnumeric_units():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S13")

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},{store_id},2026-12-07,abc,100.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            assert response.get_json()["rows_loaded"] == 0
            assert len(response.get_json()["rejected_rows"]) == 1

        finally:
            _cleanup_sales_fixture(sku_id, store_id)


def test_s14_nonnumeric_net_sales():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S14")

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},{store_id},2026-12-07,10,abc\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            assert response.get_json()["rows_loaded"] == 0
            assert len(response.get_json()["rejected_rows"]) == 1

        finally:
            _cleanup_sales_fixture(sku_id, store_id)


def test_s15_weekly_aggregation():
    app = create_app()

    with app.app_context():
        sku_id, store_id = _create_sales_fixture("S15")
        week_start = date(2026, 12, 7)

        try:
            csv_content = (
                "sku_id,store_id,sale_date,units,net_sales\n"
                f"{sku_id},{store_id},2026-12-07,10,100.00\n"
                f"{sku_id},{store_id},2026-12-10,20,200.00\n"
            )

            response = _import_sales_csv(app, csv_content)

            assert response.status_code == 200
            result = response.get_json()

            assert result["rows_loaded"] == 1
            assert result["rejected_rows"] == []

            sales = db.session.get(
                SalesWeekly,
                (sku_id, store_id, week_start)
            )

            assert sales is not None
            assert sales.units == 30
            assert Decimal(str(sales.net_sales)) == Decimal("300.00")

        finally:
            _cleanup_sales_fixture(sku_id, store_id)
