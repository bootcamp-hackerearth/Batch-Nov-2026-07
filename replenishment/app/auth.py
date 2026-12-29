"""Login and roles. AUTH_ENABLED=false turns the checks off (tests, local debugging)."""
import os

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import check_password_hash

from app.api import api
from app.db.models import AppUser
from app.extensions import database

ROLES = ("planner", "category_manager")
TOKEN_SECONDS = 8 * 3600


def serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="login")


@api.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}
    user = database.session.get(AppUser, str(data.get("user_id", "")))
    if user is None or not check_password_hash(user.password_hash, str(data.get("password", ""))):
        return jsonify({"error": "Invalid user or password"}), 401
    return jsonify({"token": serializer().dumps(user.user_id), "role": user.role})


@api.before_request
def check_access():
    """GET: any user. Decisions: category_manager. Other POSTs: planner."""
    g.user_id = None
    if os.getenv("AUTH_ENABLED", "true").lower() == "false" or request.endpoint == "api.login":
        return None
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    try:
        user = database.session.get(AppUser, serializer().loads(token, max_age=TOKEN_SECONDS))
    except BadSignature:  # also covers expired tokens
        user = None
    if user is None:
        return jsonify({"error": "Login required"}), 401
    if request.method == "POST":
        needed = "category_manager" if request.path.endswith("/decision") else "planner"
        if user.role != needed:
            return jsonify({"error": f"Role {needed} required"}), 403
    g.user_id = user.user_id
    return None
