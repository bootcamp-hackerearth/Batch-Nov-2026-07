from app.extensions import db

class Store(db.Model):
    __tablename__ = "store"

    store_id = db.Column(
        db.String(50),
        primary_key=True
    )

    format = db.Column(
        db.String(20),
        nullable=False
    )

    region = db.Column(
        db.String(100),
        nullable=False
    )

    __table_args__ = (
        db.CheckConstraint(
            "format IN ('flagship', 'standard', 'express')",
            name="ck_store_format"
        ),
    )

    weekly_sales = db.relationship(
        "SalesWeekly",
        back_populates="store"
    )

    def to_dict(self):
        return {
            "store_id": self.store_id,
            "format": self.format,
            "region": self.region
        }

    def __repr__(self):
        return f"<Store {self.store_id}>"