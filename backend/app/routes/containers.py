from app.services.docker_service import DockerService
from docker.errors import NotFound
from flask import Blueprint, jsonify

container_routes = Blueprint("containers", __name__)

docker_service = DockerService()


@container_routes.get("/containers")
def get_containers():

    containers = docker_service.get_containers()

    return jsonify([container.to_dict() for container in containers])


@container_routes.get("/containers/<container_id>")
def get_container(container_id):

    try:
        container = docker_service.get_container(container_id)

        return jsonify(container.to_dict())

    except NotFound:
        return jsonify({"error": "Container not found"}), 404


@container_routes.post("/containers/<container_id>/restart")
def restart_container(container_id):

    try:
        docker_service.restart_container(container_id)

        return jsonify({"message": "Container restarted"})

    except NotFound:
        return jsonify({"error": "Container not found"}), 404
