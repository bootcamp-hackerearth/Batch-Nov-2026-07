from flask import Blueprint

recommendations_bp = Blueprint(
    "recommendations",
    __name__,
    url_prefix="/api/v1/recommendations"
)
