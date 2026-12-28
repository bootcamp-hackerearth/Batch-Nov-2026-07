from flask import Blueprint, current_app, send_from_directory
import os

web_bp = Blueprint("web", __name__)


@web_bp.route("/", methods=["GET"])
def home():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "index.html")