
from flask import Blueprint, current_app, send_from_directory
import os

web_bp = Blueprint("web", __name__)


@web_bp.route("/", methods=["GET"])
def home():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "index.html")


@web_bp.route("/forecasts", methods=["GET"])
def forecasts():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "forecasts.html")


@web_bp.route("/accuracy", methods=["GET"])
def accuracy():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "accuracy.html")


@web_bp.route("/replenishment", methods=["GET"])
def replenishment():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "replenishment.html")


@web_bp.route("/sales", methods=["GET"])
def sales():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "sales.html")


@web_bp.route("/inventory", methods=["GET"])
def inventory():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "inventory.html")

@web_bp.route("/approvals", methods=["GET"])
def approvals():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "approvals.html")

@web_bp.route("/purchase-orders", methods=["GET"])
def purchase_orders():
    pages_dir = os.path.join(current_app.static_folder, "pages")
    return send_from_directory(pages_dir, "purchase-orders.html")