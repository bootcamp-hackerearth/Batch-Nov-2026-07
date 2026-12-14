
from app.extensions import db


class Holiday(db.Model):
    __tablename__ = "holiday"

    holiday_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    holiday_name = db.Column(
        db.String(100),
        nullable=False
    )

    holiday_date = db.Column(
        db.Date,
        nullable=False
    )
