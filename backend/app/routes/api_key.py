import hmac

from flask import current_app, jsonify, request


def require_api_key():
    api_key = current_app.config.get("API_KEY", "")
    provided_key = request.headers.get("X-API-Key", "")
    if not api_key or not hmac.compare_digest(
        provided_key.encode("utf-8"),
        api_key.encode("utf-8"),
    ):
        return jsonify({"error": "Valid API key required"}), 401
