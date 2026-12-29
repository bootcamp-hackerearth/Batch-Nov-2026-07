
from sqlalchemy import (
    CheckConstraint,
    Numeric,
    JSON,
    DateTime,
    ForeignKey
)
from app.extensions import db


class SKU(db.Model):
    __tablename__ = "sku"

    __table_args__ = (
        CheckConstraint("case_pack >= 1", name="check_case_pack"),
        CheckConstraint("moq >= 0", name="check_moq"),
        CheckConstraint(
            "lead_time_days BETWEEN 1 AND 60",
            name="check_lead_time"
        ),
    )

    sku_id = db.Column(db.String(50), primary_key=True)
    category = db.Column(db.String(100), nullable=False)
    case_pack = db.Column(db.Integer)
    moq = db.Column(db.Integer)
    lead_time_days = db.Column(db.Integer)
    unit_cost = db.Column(Numeric(12, 2))


class Store(db.Model):
    __tablename__ = "store"

    store_id = db.Column(db.String(50), primary_key=True)
    format = db.Column(db.String(20), nullable=False)
    region = db.Column(db.String(100), nullable=False)


class SalesWeekly(db.Model):
    __tablename__ = "sales_weekly"

    __table_args__ = (
        CheckConstraint("units >= 0", name="check_sales_units"),
    )

    sku_id = db.Column(
        db.String(50),
        db.ForeignKey("sku.sku_id"),
        primary_key=True
    )
    store_id = db.Column(
        db.String(50),
        db.ForeignKey("store.store_id"),
        primary_key=True
    )
    week_start = db.Column(db.Date, primary_key=True)
    units = db.Column(db.Integer, nullable=False)
    net_sales = db.Column(Numeric(12, 2), nullable=False)
    promo_flag = db.Column(db.Boolean, nullable=False, default=False)
    holiday_flag = db.Column(db.Boolean, nullable=False, default=False)


class Forecast(db.Model):
    __tablename__ = "forecast"

    run_id = db.Column(db.String(36), primary_key=True)
    sku_id = db.Column(
        db.String(50),
        db.ForeignKey("sku.sku_id"),
        primary_key=True
    )
    store_id = db.Column(
        db.String(50),
        db.ForeignKey("store.store_id"),
        primary_key=True
    )
    week_start = db.Column(db.Date, primary_key=True)
    model = db.Column(db.String(50), nullable=False)
    units = db.Column(Numeric(10, 2), nullable=False)
    provisional = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(DateTime, nullable=True)


class ReplenishmentRec(db.Model):
    __tablename__ = "replenishment_rec"

    __table_args__ = (
        CheckConstraint("order_qty >= 0", name="check_order_qty"),
    )

    rec_id = db.Column(db.String(36), primary_key=True)
    sku_id = db.Column(
        db.String(50),
        db.ForeignKey("sku.sku_id"),
        nullable=False
    )
    store_id = db.Column(
        db.String(50),
        db.ForeignKey("store.store_id"),
        nullable=False
    )
    created_at = db.Column(DateTime, nullable=False)
    reorder_point = db.Column(Numeric(10, 2), nullable=False)
    safety_stock = db.Column(Numeric(10, 2), nullable=False)
    order_qty = db.Column(db.Integer, nullable=False)
    order_value = db.Column(Numeric(14, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    drivers = db.Column(JSON, nullable=False)


class Approval(db.Model):
    __tablename__ = "approval"

    approval_id = db.Column(db.String(36), primary_key=True)
    rec_id = db.Column(
        db.String(36),
        db.ForeignKey("replenishment_rec.rec_id"),
        nullable=False
    )
    approver = db.Column(db.String(100), nullable=False)
    decision = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.Text)
    decided_at = db.Column(db.DateTime, nullable=False)



class SalesImport(db.Model):
    __tablename__ = "sales_import"

    file_hash = db.Column(db.String(64), primary_key=True)
    file_name = db.Column(db.String(255), nullable=False)
    imported_at = db.Column(
        DateTime,
        nullable=False,
        server_default=db.func.current_timestamp()
    )
