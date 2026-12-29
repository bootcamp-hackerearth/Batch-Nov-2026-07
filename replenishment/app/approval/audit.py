from app.extensions import db
from app.db_models import Approval, ReplenishmentRec


def create_automatic_approval(recommendation):
    if recommendation.status != "auto_approved":
        return False

    db.session.flush()

    existing = Approval.query.filter_by(
        rec_id=recommendation.rec_id,
        approver="system",
        decision="approve"
    ).first()

    if existing:
        return False

    approval = Approval(
        rec_id=recommendation.rec_id,
        approver="system",
        decision="approve",
        reason=(
            "Automatically approved within "
            "order value threshold"
        )
    )

    db.session.add(approval)

    return True


def audit_automatic_approvals():
    created = 0

    try:
        recommendations = ReplenishmentRec.query.filter_by(
            status="auto_approved"
        ).order_by(
            ReplenishmentRec.rec_id
        ).with_for_update().all()

        for recommendation in recommendations:
            if create_automatic_approval(recommendation):
                created += 1

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return created