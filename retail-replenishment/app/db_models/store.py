from app.extensions import db


class Store(db.Model):
    __tablename__ = "store"

    store_id = db.Column(db.String(50), primary_key=True)
    format = db.Column(db.String(80), nullable=False)
    region = db.Column(db.String(80), nullable=False)
