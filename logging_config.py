
import logging
import os
from logging.handlers import RotatingFileHandler

from flask import request


def configure_logging(app):
    log_folder = "logs"
    os.makedirs(log_folder, exist_ok=True)

    log_handler = RotatingFileHandler(
        os.path.join(log_folder, "app.log"),
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8"
    )

    log_handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    ))

    app.logger.setLevel(logging.INFO)
    app.logger.addHandler(log_handler)

    @app.before_request
    def log_request():
        app.logger.info(
            "Incoming request | IP=%s | Method=%s | URL=%s",
            request.remote_addr,
            request.method,
            request.path
        )

    @app.after_request
    def log_response(response):
        app.logger.info(
            "Outgoing response | Method=%s | URL=%s | Status=%s",
            request.method,
            request.path,
            response.status_code
        )
        return response
