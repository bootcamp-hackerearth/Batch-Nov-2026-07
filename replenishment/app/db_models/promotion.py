from app.extensions import db

class Promotion(db.Model):
    __tablename__ = "promotion"

    promotion_id = db.Column(
        db.Integer, primary_key=True
    )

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

    name = db.Column(db.String(100), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)

    __table_args__ = (
        db.CheckConstraint(
            "end_date >= start_date",
            name="ck_promotion_dates"
        ),
    )