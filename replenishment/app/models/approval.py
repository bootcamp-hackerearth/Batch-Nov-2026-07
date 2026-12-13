from app.extensions import db


class Approval(db.Model):
    __tablename__ = "approval"

    approval_id = db.Column(db.String(36), primary_key=True)

    rec_id = db.Column(
        db.String(36),
        db.ForeignKey("replenishment_rec.rec_id"),
        nullable=False
    )

    approver = db.Column(db.String(100), nullable=False)

    decision = db.Column(db.String(10), nullable=False)

    reason = db.Column(db.Text)

    decided_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp()
    )