from flask import Blueprint

forecasts_bp = Blueprint(
    "forecasts",
    __name__,
    url_prefix="/api/v1/forecasts"
)
