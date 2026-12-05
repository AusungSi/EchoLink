"""Production WSGI entrypoint for EchoLink Python service."""
import os

from .utils.app import app, configure_app

configure_app(os.environ.get("ECHOLINK_CONFIG_FILE") or None)
