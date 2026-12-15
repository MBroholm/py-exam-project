from app.routes.api_key import require_api_key
from app.services.admin_auth_service import (
    AdminAlreadyConfiguredError,
    AdminAuthService,
    InvalidSetupTokenError,
)
from flask import Blueprint, jsonify, request

auth_routes = Blueprint("auth", __name__)
# Auth payloads contain only credentials, so cap their size before JSON parsing.
MAX_AUTH_REQUEST_SIZE = 16 * 1024
admin_auth_service = AdminAuthService()

# The frontend API key is separate from the password required by dashboard users.
auth_routes.before_request(require_api_key)


# Count login attempts only after the frontend has passed API-key validation.
# The current single-process deployment shares this in-memory attempt window.
def limit_login_attempts():
    if request.endpoint != "auth.login_admin":
        return None

    allowed, retry_after = admin_auth_service.allow_login_attempt()
    if not allowed:
        return (
            jsonify({"error": "Too many login attempts"}),
            429,
            {"Retry-After": str(retry_after)},
        )


auth_routes.before_request(limit_login_attempts)


@auth_routes.get("/auth/status")
def get_admin_auth_status():
    # On a fresh install this creates and logs the one-time setup token.
    return jsonify({"configured": admin_auth_service.get_setup_status()})


@auth_routes.post("/auth/setup")
def setup_admin_password():
    request.max_content_length = MAX_AUTH_REQUEST_SIZE
    payload = request.get_json()
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("setup_token"), str)
        or not isinstance(payload.get("password"), str)
    ):
        return (
            jsonify({"error": "Expected setup_token and password strings"}),
            400,
        )

    try:
        admin_auth_service.set_password(
            payload["setup_token"],
            payload["password"],
        )
    except InvalidSetupTokenError:
        return jsonify({"error": "Invalid setup token"}), 403
    except AdminAlreadyConfiguredError:
        return jsonify({"error": "Admin password is already configured"}), 409
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    return jsonify({"configured": True})


@auth_routes.post("/auth/login")
def login_admin():
    request.max_content_length = MAX_AUTH_REQUEST_SIZE
    payload = request.get_json()
    if not isinstance(payload, dict) or not isinstance(
        payload.get("password"),
        str,
    ):
        return jsonify({"error": "Expected a password string"}), 400

    if not admin_auth_service.verify_password(payload["password"]):
        return jsonify({"error": "Invalid password"}), 401

    return jsonify({"authenticated": True})
