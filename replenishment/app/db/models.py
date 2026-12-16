from decimal import Decimal
from datetime import date

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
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
        primary_key=True
    )

    category: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    case_pack: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    moq: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0")
    )

    lead_time_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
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

    __table_args__ = {
        "mysql_engine": "InnoDB",
        "mysql_charset": "utf8mb4",
    }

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