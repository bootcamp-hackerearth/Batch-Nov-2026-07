from app.extensions import db


class SKU(db.Model):
    __tablename__ = "sku"

    sku_id = db.Column(db.String(50), primary_key=True)
    category = db.Column(db.String(100), nullable=False)
    case_pack = db.Column(db.Integer, nullable=False, default=1)
    moq = db.Column(db.Integer, nullable=False, default=1)
    lead_time_days = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Numeric(12, 2), nullable=False)

    __table_args__ = (
        db.CheckConstraint("case_pack > 0", name="ck_sku_case_pack_positive"),
        db.CheckConstraint("moq > 0", name="ck_sku_moq_positive"),
        db.CheckConstraint("lead_time_days >= 0", name="ck_sku_lead_time_nonnegative"),
        db.CheckConstraint("unit_cost >= 0", name="ck_sku_unit_cost_nonnegative"),
    )
