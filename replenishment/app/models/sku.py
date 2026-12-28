from app.extensions import db


class SKU(db.Model):
    __tablename__ = "sku"

    __table_args__ = (
        db.CheckConstraint(
            "case_pack >= 1", name="chk_sku_case_pack"
        ),
        db.CheckConstraint(
            "lead_time_days BETWEEN 1 AND 60",
            name="chk_sku_lead_time"
        ),
        db.CheckConstraint(
            "moq >= 0", name="chk_sku_moq"
        ),
    )

    sku_id = db.Column(db.String(50), primary_key=True)
    category = db.Column(db.String(100), nullable=False)
    case_pack = db.Column(db.Integer, nullable=False)

    moq = db.Column(
        db.Integer,
        nullable=False,
        default=0,
        server_default="0"
    )

    lead_time_days = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Numeric(12, 2), nullable=False)

    product_name = db.Column(
        db.String(100),
        nullable=False,
        server_default="Unknown Product"
    )

    is_discontinued = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        server_default=db.text("0")
    )