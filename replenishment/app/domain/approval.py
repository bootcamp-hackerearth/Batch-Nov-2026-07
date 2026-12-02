from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from app.domain.validators import clean_text, to_utc_datetime, to_uuid

DECISIONS = ("approve", "reject")

@dataclass
class Approval:
    approval_id: UUID
    rec_id: UUID            # FK replenishment_rec
    approver: str           # user id
    decision: str           # approve or reject
    reason: str             # required when rejecting
    decided_at: datetime    # UTC

    def __post_init__(self) -> None:
        self.approval_id = to_uuid(self.approval_id, "approval_id")
        self.rec_id = to_uuid(self.rec_id, "rec_id")
        self.approver = clean_text(self.approver, "approver")

        self.decision = clean_text(self.decision, "decision").lower()
        if self.decision not in DECISIONS:
            raise ValueError("decision must be 'approve' or 'reject'")
        
        self.reason = " ".join((self.reason or "").split())
        if self.decision == "reject" and not self.reason:
            raise ValueError("reason is required when rejecting")
        
        self.decided_at = to_utc_datetime(self.decided_at, "decided_at")