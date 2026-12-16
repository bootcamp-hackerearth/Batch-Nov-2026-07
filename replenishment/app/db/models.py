"""SQLAlchemy models for the RET-CP-01 tables (TDD section 13)."""
from decimal import Decimal

from sqlalchemy import CheckConstraint, Integer, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Sku(Base):
    """sku: product master used for replenishment."""

    __tablename__ = "sku"
    __table_args__ = (
        CheckConstraint("case_pack >= 1", name="case_pack"),
        CheckConstraint("moq >= 0", name="moq"),
        CheckConstraint("lead_time_days BETWEEN 1 AND 60", name="lead_time"),
        CheckConstraint("unit_cost >= 0", name="unit_cost"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    sku_id: Mapped[str] = mapped_column(String(50), primary_key=True, comment="unique product code")
    category: Mapped[str] = mapped_column(String(100), nullable=False, comment="used for model grouping")
    case_pack: Mapped[int] = mapped_column(Integer, nullable=False, comment="must be 1 or more")
    moq: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0"),
        comment="minimum order quantity, 0 if none")
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False, comment="1 to 60")
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, comment="cost in INR")

    def __repr__(self) -> str:
        return f"Sku({self.sku_id!r}, {self.category!r}, case_pack={self.case_pack}, lead_time_days={self.lead_time_days})"
