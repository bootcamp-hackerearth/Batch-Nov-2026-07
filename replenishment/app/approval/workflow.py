#Approval workflow (F-07, R-01), TDD section 16
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal
from typing import Callable, Dict, Iterable, List, Optional

from app import config
from app.domain.approval import DECISIONS, Approval
from app.domain.replenishment_rec import ALLOWED_TRANSITIONS, STATUSES, ReplenishmentRec
from app.domain.validators import to_uuid
from app.replenish.rules import ReorderDecision, approval_status


# --- error hierarchy: each subclass overrides status_code (matches the API errors table) ---
class WorkflowError(Exception):
    """Base class for approval workflow errors."""
    status_code = 400

class InvalidRequest(WorkflowError):
    """The request itself is wrong (HTTP 400)."""

class ReasonRequired(InvalidRequest):
    """Rejecting needs a reason (T-08, HTTP 400)."""

class UnknownRecommendation(WorkflowError):
    """No recommendation with this id (HTTP 404)."""
    status_code = 404

class NotPending(WorkflowError):
    """The recommendation is already decided (T-09, HTTP 409)."""
    status_code = 409

# --- storage: the workflow talks to this interface, not to a database ---
class RecommendationStore(ABC):
    @abstractmethod
    def add(self, rec: ReplenishmentRec) -> None: ...

    @abstractmethod
    def get(self, rec_id: uuid.UUID) -> Optional[ReplenishmentRec]: ...

    @abstractmethod
    def list_by_status(self, status: Optional[str] = None) -> List[ReplenishmentRec]: ...

    @abstractmethod
    def add_approval(self, approval: Approval) -> None: ...

    @abstractmethod
    def approvals_for(self, rec_id: uuid.UUID) -> List[Approval]: ...


class InMemoryRecommendationStore(RecommendationStore):
    """Keeps everything in dictionaries. A PostgreSQL store can replace it later."""

    def __init__(self) -> None:
        self._recs: Dict[uuid.UUID, ReplenishmentRec] = {}
        self._approvals: List[Approval] = []

    def add(self, rec: ReplenishmentRec) -> None:
        self._recs[rec.rec_id] = rec

    def get(self, rec_id: uuid.UUID) -> Optional[ReplenishmentRec]:
        return self._recs.get(rec_id)

    def list_by_status(self, status: Optional[str] = None) -> List[ReplenishmentRec]:
        recs = sorted(self._recs.values(), key=lambda r: (r.sku_id, r.store_id))
        return [r for r in recs if status is None or r.status == status]

    def add_approval(self, approval: Approval) -> None:
        self._approvals.append(approval)

    def approvals_for(self, rec_id: uuid.UUID) -> List[Approval]:
        return [a for a in self._approvals if a.rec_id == rec_id]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ApprovalWorkflow:
    """Creates recommendations and moves pending ones to approved or rejected."""

    def __init__(self, store: RecommendationStore,
                 threshold: int = config.APPROVAL_THRESHOLD_INR,
                 clock: Callable[[], datetime] = _utc_now):
        self._store = store
        self._threshold = threshold
        self._clock = clock

    def submit(self, sku_id: str, store_id: str, decision: ReorderDecision,
               drivers: Iterable[str] = ()) -> ReplenishmentRec:
        """New recommendation: auto_approved if order_value <= threshold, else pending (R-01)."""
        rec = ReplenishmentRec(
            rec_id=uuid.uuid4(), sku_id=sku_id, store_id=store_id, created_at=self._clock(),
            reorder_point=Decimal(str(decision.reorder_point)),
            safety_stock=Decimal(str(decision.safety_stock)),
            order_qty=decision.order_qty, order_value=decision.order_value,
            status=approval_status(decision.order_value, self._threshold),
            drivers=list(drivers),
        )
        self._store.add(rec)
        return rec

    def list_by_status(self, status: Optional[str] = None) -> List[ReplenishmentRec]:
        if status is not None and status not in STATUSES:
            raise InvalidRequest(f"status must be one of {STATUSES}")
        return self._store.list_by_status(status)

    def decide(self, rec_id, decision: str, approver: str, reason: str = "") -> ReplenishmentRec:
        """Approve or reject a pending recommendation. Nothing changes if any check fails."""
        try:
            rec = self._store.get(to_uuid(rec_id, "rec_id"))
        except (ValueError, TypeError):
            rec = None
        if rec is None:
            raise UnknownRecommendation("recommendation not found")

        decision = (decision or "").strip().lower()
        if decision not in DECISIONS:
            raise InvalidRequest("decision must be 'approve' or 'reject'")
        if decision == "reject" and not (reason or "").strip():
            raise ReasonRequired("reason is required when rejecting")

        target = "approved" if decision == "approve" else "rejected"
        if target not in ALLOWED_TRANSITIONS.get(rec.status, set()):
            raise NotPending(f"recommendation is {rec.status}, not pending")

        try:
            approval = Approval(uuid.uuid4(), rec.rec_id, approver, decision, reason, self._clock())
        except ValueError as exc:
            raise InvalidRequest(str(exc)) from None
        rec.status = target
        self._store.add_approval(approval)
        return rec