from datetime import datetime, timezone
from uuid import uuid4

from app.extensions import db

class ForecastRun(db.Model):

    __tablename__ = "forecast_run"

    run_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    horizon_weeks = db.Column(
        db.Integer,
        nullable=False,
        default=8
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="queued"
    )

    active_slot = db.Column(
        db.Integer,
        unique=True,
        nullable=True,
        default=1
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.CheckConstraint(
            "horizon_weeks = 8",
            name="ck_run_horizon"
        ),
        db.CheckConstraint(
            "status IN ('queued', 'running', "
            "'completed', 'failed')",
            name="ck_run_status"
        ),
        db.CheckConstraint(
            "(status IN ('queued', 'running') "
            "AND active_slot IS NOT NULL "
            "AND active_slot = 1) OR "
            "(status IN ('completed', 'failed') "
            "AND active_slot IS NULL)",
            name="ck_run_active_slot"
        ),
    )

    def to_dict(self):
        return {
            "run_id": self.run_id,
            "status": self.status
        }