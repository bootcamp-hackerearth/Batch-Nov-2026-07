"""Services for retrieving replenishment recommendations."""

from sqlalchemy import select

from app.db.models import ReplenishmentRec
from app.extensions import database


VALID_STATUSES = {
    "pending",
    "approved",
    "rejected",
    "auto_approved",
}


def get_recommendations(status: str = "pending"):
    """Retrieve replenishment recommendations by status."""

    if status not in VALID_STATUSES:
        return None

    query = select(ReplenishmentRec).where(
        ReplenishmentRec.status == status
    )

    recommendations = database.session.execute(query).scalars().all()

    return recommendations