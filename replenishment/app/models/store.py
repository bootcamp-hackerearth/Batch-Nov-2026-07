
from app.extensions import db


class Store(db.Model):
    __tablename__ = "store"

    __table_args__ = (
        db.CheckConstraint(
            "format IN ('flagship', 'standard', 'express')",
            name="chk_store_format"
        ),
    )

    store_id = db.Column(db.String(50), primary_key=True)
    format = db.Column(db.String(20))
    region = db.Column(db.String(100))

    store_name = db.Column(
        db.String(100),
        nullable=False,
        server_default="Unknown Store"
    )
