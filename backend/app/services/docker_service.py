import docker
from app.models.container import Container
from app.services.icon_service import IconService


class DockerService:
    def __init__(self):
        # Use the Docker host's configured socket or context.
        self.client = docker.from_env()
        self.icon_service = IconService()

    def get_containers(self):

        result = []

        # Include stopped containers so the dashboard can show their current state.
        containers = self.client.containers.list(all=True)

        for container in containers:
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

            result.append(
                Container(
                    id=container.short_id,
                    name=container.name,
                    status=container.status,
                    ports=ports,
                    url=url,
                    image=image_name,
                    icon=icon,
                )
            )

        return result

    def get_container(self, container_id):

        container = self.client.containers.get(container_id)

        ports = []
        url = None

        port_data = container.attrs.get("NetworkSettings", {}).get("Ports", {})

        for container_port, mappings in port_data.items():
            # Keep the same port and URL representation as the list endpoint.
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
