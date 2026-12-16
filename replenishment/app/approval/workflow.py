from datetime import datetime, timezone
from uuid import uuid4

from flask import abort

from app.extensions import db
from app.db_models import Approval, ReplenishmentRec


def process_decision(rec_id, decision, reason="", approver="manager"):

    if decision not in ("approve", "reject"):
        abort(400, description="Invalid decision")

    if not isinstance(reason, str):
        abort(400, description="Reason must be a string")

    reason = reason.strip()

    recommendation = ReplenishmentRec.query.filter_by(
        rec_id=rec_id
    ).with_for_update().first()

    if recommendation is None:
        abort(404, description="Recommendation not found")

    if recommendation.status != "pending":
        abort(409, description="Recommendation is not pending")

    if decision == "reject" and not reason:
        abort(400, description="Rejection reason is required")

    if decision == "approve":
        new_status = "approved"
    else:
        new_status = "rejected"

    recommendation.status = new_status

    approval = Approval(
        approval_id=str(uuid4()),
        rec_id=rec_id,
        approver=approver,
        decision=decision,
        reason=reason,
        decided_at=datetime.now(timezone.utc).replace(tzinfo=None)
    )

    try:
        db.session.add(approval)
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return new_status
