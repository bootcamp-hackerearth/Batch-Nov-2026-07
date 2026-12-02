
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Approval:
    approval_id: str
    rec_id: str
    approver: str
    decision: str
    reason: str
    decided_at: datetime

    def __post_init__(self):
        # Validate identifiers
        if not self.approval_id.strip():
            raise ValueError("Approval ID cannot be empty")

        if not self.rec_id.strip():
            raise ValueError("Recommendation ID cannot be empty")

        if not self.approver.strip():
            raise ValueError("Approver cannot be empty")

        # Validate decision
        allowed_decisions = {"approved", "rejected"}

        if self.decision not in allowed_decisions:
            raise ValueError(
                f"Invalid decision: {self.decision}"
            )

        # A rejection must have a reason
        if self.decision == "rejected" and not self.reason.strip():
            raise ValueError("A rejection reason is required")

        # Validate timestamp
        if not isinstance(self.decided_at, datetime):
            raise TypeError("decided_at must be a datetime")
