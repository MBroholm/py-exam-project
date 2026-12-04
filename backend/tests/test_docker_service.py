import unittest
from unittest.mock import Mock, patch

from app.services.docker_service import DASHBOARD_EXCLUDE_LABEL, DockerService


class TestDockerService(unittest.TestCase):
    def setUp(self):
        self.container = Mock()
        self.container.short_id = "abc123"
        self.container.name = "nginx"
        self.container.status = "running"
        self.container.labels = {}
        self.container.attrs = {
            "Config": {"Image": "nginx:latest"},
            "NetworkSettings": {"Ports": {}},
        }

        self.docker_client = Mock()
        self.docker_client.containers.list.return_value = [self.container]
        self.docker_client.containers.get.return_value = self.container

        docker_client_patcher = patch(
            "app.services.docker_service.docker.from_env",
            return_value=self.docker_client,
        )
        self.addCleanup(docker_client_patcher.stop)
        docker_client_patcher.start()

        self.service = DockerService()
        self.service.icon_service = Mock()
        self.service.icon_service.get_icon.return_value = "🐳"

    def test_get_containers_ShouldReturnSummary_WhenImageIsMissingLocally(self):
        result = self.service.get_containers()

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].image, "nginx:latest")
        self.docker_client.containers.list.assert_called_once_with(all=True)

    def test_get_containers_ShouldExcludeLabeledContainers_WhenListing(self):
        hidden_container = Mock()
        hidden_container.labels = {DASHBOARD_EXCLUDE_LABEL: "true"}
        self.docker_client.containers.list.return_value = [
            hidden_container,
            self.container,
        ]

        result = self.service.get_containers()

        self.assertEqual([container.name for container in result], ["nginx"])

    def test_get_container_ShouldReturnSummary_WhenImageIsMissingLocally(self):
        result = self.service.get_container("abc123")

        self.assertEqual(result.image, "nginx:latest")
        self.docker_client.containers.get.assert_called_once_with("abc123")

    def test_get_container_summaries_ShouldMatchPortsAndPublishedPort_WhenPortsAreMapped(self):
        self.container.attrs["NetworkSettings"]["Ports"] = {
            "80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}],
            "443/tcp": None,
        }

        list_result = self.service.get_containers()[0]
        detail_result = self.service.get_container("abc123")

        for result in (list_result, detail_result):
            self.assertEqual(result.ports, ["80/tcp", "443/tcp"])
            self.assertEqual(result.published_port, "8080")


if __name__ == "__main__":
    unittest.main()
