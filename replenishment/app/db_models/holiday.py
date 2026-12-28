from app.extensions import db

class Holiday(db.Model):
    __tablename__ = "holiday"

    holiday_date = db.Column(
        db.Date, primary_key=True
    )

    name = db.Column(
        db.String(100), nullable=False
    )