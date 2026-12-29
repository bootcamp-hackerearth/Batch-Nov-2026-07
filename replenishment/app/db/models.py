from decimal import Decimal
from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CHAR,
    DateTime,
    JSON,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import database

class Sku(database.Model):
    """Product master used for replenishment."""

    __tablename__ = "sku"

    __table_args__ = (
        CheckConstraint("case_pack >= 1", name="case_pack"),
        CheckConstraint("moq >= 0", name="moq"),
        CheckConstraint(
            "lead_time_days BETWEEN 1 AND 60",
            name="lead_time"
        ),
        CheckConstraint("unit_cost >= 0", name="unit_cost"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    sku_id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
        comment="unique product code"
    )

    category: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="used for model grouping"
    )

    case_pack: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="must be 1 or more"
    )

    moq: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
        comment="minimum order quantity, 0 if none"
    )

    lead_time_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="1 to 60"
    )

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment="cost in INR"
    )

    def __repr__(self) -> str:
        return (
            f"Sku('{self.sku_id}', '{self.category}', "
            f"case_pack={self.case_pack}, "
            f"lead_time_days={self.lead_time_days})"
        )


class Store(database.Model):
    """Store master used for replenishment."""

    __tablename__ = "store"

    __table_args__ = (
        CheckConstraint("format IN ('flagship', 'standard', 'express')", name="format"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    store_id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True
    )

    format: Mapped[str] = mapped_column(
        String(50)
    )

    region: Mapped[str] = mapped_column(
        String(100)
    )


class SalesWeekly(database.Model):
    """Weekly aggregated sales for each SKU and store."""

    __tablename__ = "sales_weekly"

    __table_args__ = (
        CheckConstraint("units >= 0", name="units"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    sku_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("sku.sku_id"),
        primary_key=True
    )

    store_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("store.store_id"),
        primary_key=True
    )

    week_start: Mapped[date] = mapped_column(
        Date,
        primary_key=True
    )

    units: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    net_sales: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    promo_flag: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    holiday_flag: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

class Forecast(database.Model):
    """Forecast output for a SKU-store-week within a forecast run."""

    __tablename__ = "forecast"

    __table_args__ = (
        CheckConstraint(
            "model = 'baseline' OR model LIKE 'lgbm_%'",
            name="model",
        ),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    run_id: Mapped[str] = mapped_column(
        CHAR(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    sku_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("sku.sku_id"),
        primary_key=True,
    )

    store_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("store.store_id"),
        primary_key=True,
    )

    week_start: Mapped[date] = mapped_column(
        Date,
        primary_key=True,
    )

    model: Mapped[str] = mapped_column(
        String(100),
        primary_key=True,
        nullable=False,
    )

    units: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    provisional: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("0"),
    )
    is_holdout: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )


class ReplenishmentRec(database.Model):
    """Replenishment recommendation and its current approval status."""

    __tablename__ = "replenishment_rec"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'auto_approved')",
            name="status",
        ),
        CheckConstraint("order_qty >= 0", name="order_qty"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    rec_id: Mapped[str] = mapped_column(
        CHAR(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    sku_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("sku.sku_id"),
        nullable=False,
    )

    store_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("store.store_id"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
    )

    reorder_point: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    safety_stock: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    order_qty: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    order_value: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    drivers: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
    )

class Approval(database.Model):
    """Decision history for replenishment recommendations."""

    __tablename__ = "approval"

    __table_args__ = (
        CheckConstraint(
            "decision IN ('approve', 'reject')",
            name="decision",
        ),
        CheckConstraint(
            "decision != 'reject' OR reason IS NOT NULL",
            name="reason_required",
        ),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    approval_id: Mapped[str] = mapped_column(
        CHAR(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    rec_id: Mapped[str] = mapped_column(
        CHAR(36),
        ForeignKey("replenishment_rec.rec_id"),
        nullable=False,
    )

    approver: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    decision: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
    )

class ForecastRun(database.Model):
    """Tracks the status and configuration of a forecast run."""

    __tablename__ = "forecast_run"

    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')",
            name="status",
        ),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    run_id: Mapped[str] = mapped_column(
        CHAR(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    horizon_weeks: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="queued",
        server_default=text("'queued'"),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
    )

class Inventory(database.Model):
    """Current inventory position for each SKU and store."""

    __tablename__ = "inventory"

    __table_args__ = (
        CheckConstraint("on_hand >= 0", name="on_hand"),
        CheckConstraint("on_order >= 0", name="on_order"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    sku_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("sku.sku_id"),
        primary_key=True,
    )

    store_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("store.store_id"),
        primary_key=True,
    )

    on_hand: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    on_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

class SalesDaily(database.Model):
    """Daily sales for each SKU and store."""

    __tablename__ = "sales_daily"

    __table_args__ = (
        CheckConstraint("units >= 0", name="units"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    sku_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("sku.sku_id"),
        primary_key=True,
    )

    store_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("store.store_id"),
        primary_key=True,
    )

    sale_date: Mapped[date] = mapped_column(
        Date,
        primary_key=True,
    )

    units: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    net_sales: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )


class Promotion(database.Model):
    """Promotion calendar, applied to a SKU in every store."""

    __tablename__ = "promotion"

    promo_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku_id: Mapped[str] = mapped_column(String(50), ForeignKey("sku.sku_id"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)


class Holiday(database.Model):
    """National holidays."""

    __tablename__ = "holiday"

    holiday_date: Mapped[date] = mapped_column(Date, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)


class SalesReturn(database.Model):
    """Returns feed. Kept apart from sales, so demand history is not reduced."""

    __tablename__ = "sales_return"

    __table_args__ = (CheckConstraint("units < 0", name="units"),)

    sku_id: Mapped[str] = mapped_column(String(50), ForeignKey("sku.sku_id"), primary_key=True)
    store_id: Mapped[str] = mapped_column(String(50), ForeignKey("store.store_id"), primary_key=True)
    return_date: Mapped[date] = mapped_column(Date, primary_key=True)
    units: Mapped[int] = mapped_column(Integer, nullable=False)
    net_sales: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class AppUser(database.Model):
    """Login user with a role."""

    __tablename__ = "app_user"

    __table_args__ = (
        CheckConstraint("role IN ('planner', 'category_manager')", name="role"),
    )

    user_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
