import docker
from app.models.container import Container
from app.services.icon_service import IconService

DASHBOARD_EXCLUDE_LABEL = "io.github.mbroholm.py-exam-project.hide-from-dashboard"


class DockerService:
    def __init__(self):
        # Use the Docker host's configured socket or context.
        self.client = docker.from_env()
        self.icon_service = IconService()

    def get_containers(self):
        # Include stopped containers so the dashboard can show their current state.
        containers = self.client.containers.list(all=True)
        return [
            self._to_container_summary(container)
            for container in containers
            if container.labels.get(DASHBOARD_EXCLUDE_LABEL) != "true"
        ]

    def get_container(self, container_id):
        container = self.client.containers.get(container_id)
        return self._to_container_summary(container)

    def _to_container_summary(self, container):
        ports = []
        url = None

        port_data = container.attrs.get("NetworkSettings", {}).get("Ports", {})

        for container_port, mappings in port_data.items():
            # Show container-side ports; launch links use the first published host port.
            ports.append(container_port)

            if mappings and url is None:
                host_port = mappings[0]["HostPort"]
                # This assumes the browser is on the Docker host.
                url = f"http://localhost:{host_port}"

        image_name = self._get_image_name(container)
        icon = self.icon_service.get_icon(image_name, container.name)

        return Container(
            id=container.short_id,
            name=container.name,
            status=container.status,
            ports=ports,
            url=url,
            image=image_name,
            icon=icon,
        )

    def restart_container(self, container_id):

        container = self.client.containers.get(container_id)

        container.restart()

        return True

    @staticmethod
    def _get_image_name(container):
        # Read the stored image reference without inspecting an image that may be removed.
        return container.attrs.get("Config", {}).get("Image") or "unknown"
