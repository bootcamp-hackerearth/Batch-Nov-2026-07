from app.extensions import db


class SKU(db.Model):
    __tablename__ = "sku"

    sku_id = db.Column(db.String(50), primary_key=True)
    category = db.Column(db.String(100), nullable=False)
    case_pack = db.Column(db.Integer, nullable=False)
    moq = db.Column(db.Integer, nullable=False, default=0)
    lead_time_days = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Numeric(12, 2), nullable=False)