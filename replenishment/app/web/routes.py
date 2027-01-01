"""Serves the front-end pages. Data is loaded in the browser from /api/v1."""
from flask import Blueprint, current_app, redirect, send_from_directory

web = Blueprint("web", __name__)

PAGES = {
    "/login": "login.html",
    "/dashboard": "index.html",
    "/forecasts/new": "forecast_form.html",
    "/forecasts": "forecasts.html",
    "/accuracy": "accuracy.html",
    "/recommendations": "recommendations.html",
}


@web.get("/")
def home():
    return redirect("/dashboard")


def serve(filename):
    return lambda: send_from_directory(f"{current_app.static_folder}/pages", filename)


for url, filename in PAGES.items():
    web.add_url_rule(url, filename.removesuffix(".html"), serve(filename))
