import os

from flask import Flask

from app.routes import auth as auth_module
from app.routes.auth import auth_routes
from app.routes.containers import container_routes


def create_app():
    """Create the Flask application and register its routes."""
    app = Flask(__name__)
    app.config["API_KEY"] = os.environ.get("API_KEY", "")

    auth_module.admin_auth_service.initialize_setup()
    app.register_blueprint(auth_routes)
    app.register_blueprint(container_routes)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app
