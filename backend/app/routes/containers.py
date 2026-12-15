import hmac

from app.services.docker_service import DockerService
from app.services.icon_service import CUSTOM_ICON_PREFIX, IconService
from docker.errors import NotFound
from flask import Blueprint, current_app, jsonify, request, send_from_directory

container_routes = Blueprint("containers", __name__)

# Reuse the Docker client and icon paths across API requests.
docker_service = DockerService()
icon_service = IconService()


@container_routes.before_request
def require_api_key():
    api_key = current_app.config.get("API_KEY", "")
    provided_key = request.headers.get("X-API-Key", "")
    if not api_key or not hmac.compare_digest(
        provided_key.encode("utf-8"),
        api_key.encode("utf-8"),
    ):
        return jsonify({"error": "Valid API key required"}), 401


@container_routes.get("/icons/<path:icon_name>")
def get_icon_file(icon_name):
    if icon_name.startswith(CUSTOM_ICON_PREFIX):
        return send_from_directory(
            icon_service.custom_icons_dir,
            icon_name.removeprefix(CUSTOM_ICON_PREFIX),
        )

    return send_from_directory(icon_service.icons_dir, icon_name)


@container_routes.get("/containers")
def get_containers():

    containers = docker_service.get_containers()

    return jsonify([container.to_dict() for container in containers])


@container_routes.get("/containers/<container_id>")
def get_container(container_id):

    try:
        container = docker_service.get_container(container_id)

        return jsonify(container.to_dict())

    # Translate Docker's missing-container exception into an API-level 404.
    except NotFound:
        return jsonify({"error": "Container not found"}), 404


@container_routes.post("/containers/<container_id>/restart")
def restart_container(container_id):

    try:
        docker_service.restart_container(container_id)

        return jsonify({"message": "Container restarted"})

    # Match the lookup endpoint's response when the requested ID does not exist.
    except NotFound:
        return jsonify({"error": "Container not found"}), 404


@container_routes.put("/containers/<container_id>/web-port")
def set_web_port(container_id):
    payload = request.get_json()
    if not isinstance(payload, dict) or "port" not in payload:
        return jsonify({"error": "Expected a JSON object with a port field"}), 400

    container_port = payload["port"]
    if container_port is not None and not isinstance(container_port, str):
        return jsonify({"error": "Port must be a string or null"}), 400

    try:
        docker_service.set_web_port(container_id, container_port)
        return jsonify({"web_port": container_port})
    except NotFound:
        return jsonify({"error": "Container not found"}), 404
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@container_routes.put("/containers/<container_id>/web-path")
def set_web_path(container_id):
    payload = request.get_json()
    if not isinstance(payload, dict) or "path" not in payload:
        return jsonify({"error": "Expected a JSON object with a path field"}), 400
    if not isinstance(payload["path"], str):
        return jsonify({"error": "Path must be a string"}), 400

    try:
        path = docker_service.set_web_path(container_id, payload["path"])
        return jsonify({"web_path": path})
    except NotFound:
        return jsonify({"error": "Container not found"}), 404
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@container_routes.put("/containers/<container_id>/hidden")
def set_container_hidden(container_id):
    payload = request.get_json()
    if not isinstance(payload, dict) or not isinstance(payload.get("hidden"), bool):
        return (
            jsonify({"error": "Expected a JSON object with a boolean hidden field"}),
            400,
        )

    try:
        hidden = docker_service.set_container_hidden(container_id, payload["hidden"])
        return jsonify({"hidden": hidden})
    except NotFound:
        return jsonify({"error": "Container not found"}), 404
