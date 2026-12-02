import unittest
from unittest.mock import Mock, patch

from app.services.docker_service import DockerService


class TestDockerService(unittest.TestCase):
    def setUp(self):
        self.container = Mock()
        self.container.short_id = "abc123"
        self.container.name = "nginx"
        self.container.status = "running"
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

    def test_get_container_ShouldReturnSummary_WhenImageIsMissingLocally(self):
        result = self.service.get_container("abc123")

        self.assertEqual(result.image, "nginx:latest")
        self.docker_client.containers.get.assert_called_once_with("abc123")


if __name__ == "__main__":
    unittest.main()
