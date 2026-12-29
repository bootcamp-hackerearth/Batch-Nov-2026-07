"""Request log with an ID that is also returned to the caller."""
import logging
import time
from uuid import uuid4

from flask import g, jsonify, request
from werkzeug.exceptions import HTTPException

logger = logging.getLogger("requests")


def init_request_logging(app):
    @app.before_request
    def start():
        g.request_id, g.started = str(uuid4()), time.perf_counter()

    @app.after_request
    def finish(response):
        response.headers["X-Request-ID"] = g.request_id
        logger.info("%s %s %s %.0fms id=%s", request.method, request.path,
                    response.status_code, (time.perf_counter() - g.started) * 1000,
                    g.request_id)
        return response

    @app.errorhandler(Exception)
    def unexpected(error):
        if isinstance(error, HTTPException):
            return error
        logger.exception("unhandled error id=%s", g.request_id)
        return jsonify({"error": "Internal server error", "request_id": g.request_id}), 500
