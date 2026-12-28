from app.extensions import db
from app.db_models import Approval, ReplenishmentRec

def audit_automatic_approvals():
    created = 0

    try:
        recommendations = ReplenishmentRec.query.filter_by(
            status="auto_approved"
        ).with_for_update().all()

        for recommendation in recommendations:
            existing = Approval.query.filter_by(
                rec_id=recommendation.rec_id,
                approver="system",
                decision="approve"
            ).first()

            if existing:
                continue

            approval = Approval(
                rec_id=recommendation.rec_id,
                approver="system",
                decision="approve",
                reason="Automatically approved within order value threshold"
            )

            db.session.add(approval)
            created += 1

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return created