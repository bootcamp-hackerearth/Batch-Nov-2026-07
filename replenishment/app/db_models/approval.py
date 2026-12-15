from datetime import datetime, timezone
from uuid import uuid4

from app.extensions import db


class Approval(db.Model):
    __tablename__ = "approval"

    approval_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    rec_id = db.Column(
        db.String(36),
        db.ForeignKey("replenishment_rec.rec_id"),
        nullable=False
    )

    approver = db.Column(
        db.String(100),
        nullable=False
    )

    decision = db.Column(
        db.String(10),
        nullable=False
    )

    reason = db.Column(
        db.Text,
        nullable=True
    )

    decided_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc).replace(
            tzinfo=None
        )
    )

    recommendation = db.relationship(
        "ReplenishmentRec",
        backref="approvals"
    )

    __table_args__ = (
        db.CheckConstraint(
            "decision IN ('approve', 'reject')",
            name="ck_approval_decision"
        ),
        db.CheckConstraint(
            "decision <> 'reject' OR "
            "(reason IS NOT NULL AND "
            "CHAR_LENGTH(TRIM(reason)) > 0)",
            name="ck_approval_reason"
        ).ddl_if(dialect="mysql"),
        db.CheckConstraint(
            "decision <> 'reject' OR "
            "(reason IS NOT NULL AND "
            "LENGTH(TRIM(reason)) > 0)",
            name="ck_approval_reason_sqlite"
        ).ddl_if(dialect="sqlite"),
    )

    def to_dict(self):
        return {
            "approval_id": self.approval_id,
            "rec_id": self.rec_id,
            "approver": self.approver,
            "decision": self.decision,
            "reason": self.reason,
            "decided_at": self.decided_at.isoformat() + "Z"
        }

    def __repr__(self):
        return f"<Approval {self.approval_id}>"
