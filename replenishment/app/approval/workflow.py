from replenishment.app.config import APPROVAL_THRESHOLD_INR

def get_initial_status(order_value):
    if order_value <= APPROVAL_THRESHOLD_INR:
        return "auto_approved"
    else:
        return "pending"
    
def apply_manager_decision(recommendation, decision, reason=""):
    if recommendation.status != "pending":
        raise ValueError("Only pending recommendations can be updated")

    if decision == "approve":
        recommendation.status = "approved"

    elif decision == "reject":
        if not reason.strip():
            raise ValueError("Rejection reason is required")

        recommendation.status = "rejected"

    else:
        raise ValueError("Decision must be approve or reject")

    return recommendation.status