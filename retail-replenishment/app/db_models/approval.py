from app.extensions import db


class Approval(db.Model):
    __tablename__ = "approval"

    approval_id = db.Column(db.Integer, primary_key=True)
    rec_id = db.Column(db.Integer, db.ForeignKey("replenishment_rec.rec_id"), nullable=False)
    approver = db.Column(db.String(120), nullable=False)
    decision = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.String(500))
    decided_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    __table_args__ = (
        db.CheckConstraint("decision IN ('approved', 'rejected')", name="ck_approval_decision"),
    )
