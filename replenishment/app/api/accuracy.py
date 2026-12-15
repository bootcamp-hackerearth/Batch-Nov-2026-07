from flask import Blueprint

accuracy_bp = Blueprint(
    "accuracy",
    __name__,
    url_prefix="/api/v1/accuracy"
)
