import docker
from app.config import resolve_user_data_dir
from app.models.container import Container
from app.services.container_visibility_service import ContainerVisibilityService
from app.services.icon_service import IconService
from app.services.web_path_service import WebPathService
from app.services.web_port_service import WebPortService

DASHBOARD_EXCLUDE_LABEL = "io.github.mbroholm.py-exam-project.hide-from-dashboard"
WEB_PORT_LABEL = "io.github.mbroholm.py-exam-project.web-port"


class DockerService:
    def __init__(self):
        # Use the Docker host's configured socket or context.
        self.client = docker.from_env()
        user_data_dir = resolve_user_data_dir()
        self.icon_service = IconService(user_data_dir=user_data_dir)
        self.web_path_service = WebPathService(user_data_dir)
        self.web_port_service = WebPortService(user_data_dir)
        self.container_visibility_service = ContainerVisibilityService(user_data_dir)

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
        port_data = container.attrs.get("NetworkSettings", {}).get("Ports", {})
        ports = list(port_data)

        published_web_ports = self._get_published_web_ports(port_data)
        selected_web_port, web_port_source = self._select_web_port(
            container,
            published_web_ports,
        )
        published_port = published_web_ports.get(selected_web_port)

        image_name = self._get_image_name(container)
        icon = self.icon_service.get_icon(image_name, container.name)

        return Container(
            id=container.short_id,
            name=container.name,
            status=container.status,
            ports=ports,
            published_port=published_port,
            web_ports=[
                {
                    "container_port": container_port,
                    "published_port": host_port,
                }
                for container_port, host_port in published_web_ports.items()
            ],
            web_port=selected_web_port,
            web_port_source=web_port_source,
            web_path=self.web_path_service.get_path(container.name),
            image=image_name,
            icon=icon,
            hidden=self.container_visibility_service.is_hidden(container.name),
        )

    def set_container_hidden(self, container_id, hidden):
        container = self.client.containers.get(container_id)
        self.container_visibility_service.set_hidden(container.name, hidden)
        return hidden

    def set_custom_icon(self, container_id, filename, content):
        container = self.client.containers.get(container_id)
        return self.icon_service.set_custom_icon(
            container.name,
            filename,
            content,
        )

    def clear_custom_icon(self, container_id):
        container = self.client.containers.get(container_id)
        self.icon_service.clear_custom_icon(container.name)

    def set_web_port(self, container_id, container_port):
        container = self.client.containers.get(container_id)
        published_web_ports = self._get_published_web_ports(
            container.attrs.get("NetworkSettings", {}).get("Ports", {})
        )
        if container_port is not None and container_port not in published_web_ports:
            raise ValueError("Web port must be a published TCP container port")

        self.web_port_service.set_port(container.name, container_port)
        return container_port

    def set_web_path(self, container_id, path):
        container = self.client.containers.get(container_id)
        return self.web_path_service.set_path(container.name, path)

    def start_container(self, container_id):
        container = self.client.containers.get(container_id)
        container.start()
        return True

    def stop_container(self, container_id):
        container = self.client.containers.get(container_id)
        container.stop()
        return True

    def restart_container(self, container_id):
        container = self.client.containers.get(container_id)
        container.restart()
        return True

    @staticmethod
    def _get_image_name(container):
        # Read the stored image reference without inspecting an image that may be removed.
        return container.attrs.get("Config", {}).get("Image") or "unknown"

    @staticmethod
    def _get_published_web_ports(port_data):
        published_ports = {}
        for container_port, mappings in port_data.items():
            if not container_port.endswith("/tcp") or not mappings:
                continue
            host_port = mappings[0].get("HostPort")
            if host_port:
                published_ports[container_port] = host_port
        return published_ports

    def _select_web_port(self, container, published_web_ports):
        override = self.web_port_service.get_port(container.name)
        if override is not None:
            selected_port = override if override in published_web_ports else None
            return selected_port, "override" if selected_port else "unavailable"

        label_port = container.labels.get(WEB_PORT_LABEL)
        if label_port is not None:
            selected_port = label_port if label_port in published_web_ports else None
            return selected_port, "label" if selected_port else "unavailable"

        if len(published_web_ports) == 1:
            return next(iter(published_web_ports)), "automatic"
        if len(published_web_ports) > 1:
            return None, "ambiguous"
        return None, "unavailable"
