from app.extensions import db

class SKU(db.Model):
    __tablename__ = "sku"

    sku_id = db.Column(db.String(50), primary_key=True)

    product_name = db.Column(
        db.String(150),
        nullable=False,
        default="Unnamed Product",
        server_default="Unnamed Product"
    )

    category = db.Column(db.String(100), nullable=False)
    case_pack = db.Column(db.Integer, nullable=False)
    moq = db.Column(db.Integer, nullable=False, default=0)
    lead_time_days = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Numeric(12, 2), nullable=False)

    __table_args__ = (
        db.CheckConstraint(
            "case_pack >= 1", name="ck_sku_case_pack"
        ),
        db.CheckConstraint(
            "moq >= 0", name="ck_sku_moq"
        ),
        db.CheckConstraint(
            "lead_time_days BETWEEN 1 AND 60",
            name="ck_sku_lead_time"
        ),
        db.CheckConstraint(
            "unit_cost >= 0", name="ck_sku_unit_cost"
        ),
    )

    weekly_sales = db.relationship(
        "SalesWeekly",
        back_populates="sku"
    )

    def to_dict(self):
        return {
            "sku_id": self.sku_id,
            "product_name": self.product_name,
            "category": self.category,
            "case_pack": self.case_pack,
            "moq": self.moq,
            "lead_time_days": self.lead_time_days,
            "unit_cost": float(self.unit_cost)
        }

    def __repr__(self):
        return f"<SKU {self.sku_id}>"