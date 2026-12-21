from app.extensions import db
from app.db_models.replenishment_rec import ReplenishmentRec
from app.db_models.approval import Approval


def decide_recommendation(rec_id, approver, decision, reason=None):
    recommendation = db.session.get(ReplenishmentRec, rec_id)
    if recommendation is None:
        raise LookupError("Recommendation not found")
    if recommendation.status != "pending":
        raise RuntimeError("Recommendation is not pending")
    if not approver or not approver.strip():
        raise ValueError("approver is required")
    if decision not in {"approved", "rejected"}:
        raise ValueError("decision must be approved or rejected")
    if decision == "rejected" and (not reason or not reason.strip()):
        raise ValueError("reason is required when rejecting")

    recommendation.status = decision
    approval = Approval(
        rec_id=rec_id,
        approver=approver.strip(),
        decision=decision,
        reason=reason.strip() if reason else None,
    )
    db.session.add(approval)
    db.session.commit()
    return recommendation
