import docker

from app.models.container import Container


class DockerService:
    def __init__(self):
        self.client = docker.from_env()

    def get_containers(self):

        result = []

        containers = self.client.containers.list(all=True)

        for container in containers:
            ports = []
            url = None

            port_data = container.attrs.get("NetworkSettings", {}).get("Ports", {})

            for container_port, mappings in port_data.items():
                ports.append(container_port)

                if mappings and url is None:
                    host_port = mappings[0]["HostPort"]
                    url = f"http://localhost:{host_port}"

            result.append(
                Container(
                    id=container.short_id,
                    name=container.name,
                    status=container.status,
                    ports=ports,
                    url=url,
                )
            )

        return result

    def get_container(self, container_id):

        container = self.client.containers.get(container_id)

        ports = []
        url = None

        port_data = container.attrs.get("NetworkSettings", {}).get("Ports", {})

        for container_port, mappings in port_data.items():
            ports.append(container_port)

            if mappings and url is None:
                host_port = mappings[0]["HostPort"]
                url = f"http://localhost:{host_port}"

        return Container(
            id=container.short_id,
            name=container.name,
            status=container.status,
            ports=ports,
            url=url,
        )

    def restart_container(self, container_id):

        container = self.client.containers.get(container_id)

        container.restart()

        return True
