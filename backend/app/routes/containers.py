from app.services.docker_service import DockerService
from app.services.icon_service import CUSTOM_ICON_PREFIX, IconService
from docker.errors import NotFound
from flask import Blueprint, jsonify, send_from_directory

container_routes = Blueprint("containers", __name__)

# Reuse the Docker client and icon paths across API requests.
docker_service = DockerService()
icon_service = IconService()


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
