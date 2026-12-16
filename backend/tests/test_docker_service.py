import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app.services.docker_service import (
    DASHBOARD_EXCLUDE_LABEL,
    WEB_PORT_LABEL,
    DockerService,
)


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
        self.service.web_path_service = Mock()
        self.service.web_path_service.get_path.return_value = "/"
        self.service.web_port_service = Mock()
        self.service.web_port_service.get_port.return_value = None
        self.service.container_visibility_service = Mock()
        self.service.container_visibility_service.is_hidden.return_value = False
        self.service.icon_service = Mock()
        self.service.icon_service.get_icon.return_value = "🐳"

    def test_start_and_stop_ShouldCallDockerForRequestedContainer(self):
        for action in ("start", "stop"):
            with self.subTest(action=action):
                self.docker_client.containers.get.reset_mock()
                self.assertTrue(getattr(self.service, f"{action}_container")("abc123"))
                self.docker_client.containers.get.assert_called_once_with("abc123")
                getattr(self.container, action).assert_called_once_with()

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
        self.assertEqual(result.web_path, "/")
        self.docker_client.containers.get.assert_called_once_with("abc123")

    def test_set_container_hidden_ShouldPersistVisibility_ByContainerName(self):
        result = self.service.set_container_hidden("abc123", True)

        self.assertTrue(result)
        self.service.container_visibility_service.set_hidden.assert_called_once_with(
            "nginx",
            True,
        )

    def test_set_custom_icon_ShouldUseContainerName_WhenContainerExists(self):
        self.service.icon_service.set_custom_icon.return_value = "custom/icon.png"

        result = self.service.set_custom_icon(
            "abc123",
            "icon.png",
            b"image",
        )

        self.assertEqual(result, "custom/icon.png")
        self.service.icon_service.set_custom_icon.assert_called_once_with(
            "nginx",
            "icon.png",
            b"image",
        )

    def test_clear_custom_icon_ShouldUseContainerName_WhenContainerExists(self):
        self.service.clear_custom_icon("abc123")

        self.service.icon_service.clear_custom_icon.assert_called_once_with("nginx")

    def test_init_ShouldShareConfiguredUserDataDirectory_BetweenServices(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.dict(os.environ, {"USER_DATA_DIR": temp_dir}):
                service = DockerService()

        expected_dir = Path(temp_dir).resolve()
        self.assertEqual(service.icon_service.user_data_dir, expected_dir)
        self.assertEqual(service.web_path_service.user_data_dir, expected_dir)
        self.assertEqual(service.web_port_service.user_data_dir, expected_dir)
        self.assertEqual(
            service.container_visibility_service.user_data_dir,
            expected_dir,
        )

    def test_get_container_ShouldIncludeSavedVisibility_WhenHidden(self):
        self.service.container_visibility_service.is_hidden.return_value = True

        result = self.service.get_container("abc123")

        self.assertTrue(result.hidden)
        self.service.container_visibility_service.is_hidden.assert_called_once_with(
            "nginx",
        )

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
            self.assertEqual(result.web_port, "80/tcp")
            self.assertEqual(result.web_port_source, "automatic")

    def test_get_container_ShouldUseLabel_WhenMultipleTcpPortsArePublished(self):
        self.container.attrs["NetworkSettings"]["Ports"] = {
            "80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}],
            "443/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8443"}],
            "53/udp": [{"HostIp": "0.0.0.0", "HostPort": "53"}],
        }
        self.container.labels[WEB_PORT_LABEL] = "443/tcp"

        result = self.service.get_container("abc123")

        self.assertEqual(result.web_port, "443/tcp")
        self.assertEqual(result.published_port, "8443")
        self.assertEqual(result.web_port_source, "label")
        self.assertEqual(
            result.web_ports,
            [
                {"container_port": "80/tcp", "published_port": "8080"},
                {"container_port": "443/tcp", "published_port": "8443"},
            ],
        )

    def test_get_container_ShouldPreferStoredOverride_WhenLabelIsPresent(self):
        self.container.attrs["NetworkSettings"]["Ports"] = {
            "80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}],
            "443/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8443"}],
        }
        self.container.labels[WEB_PORT_LABEL] = "80/tcp"
        self.service.web_port_service.get_port.return_value = "443/tcp"

        result = self.service.get_container("abc123")

        self.assertEqual(result.web_port, "443/tcp")
        self.assertEqual(result.published_port, "8443")
        self.assertEqual(result.web_port_source, "override")

    def test_get_container_ShouldNotGuess_WhenMultiplePortsHaveNoSelection(self):
        self.container.attrs["NetworkSettings"]["Ports"] = {
            "80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}],
            "443/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8443"}],
        }

        result = self.service.get_container("abc123")

        self.assertIsNone(result.web_port)
        self.assertIsNone(result.published_port)
        self.assertEqual(result.web_port_source, "ambiguous")

    def test_set_web_port_ShouldPersistPublishedTcpPort_WhenSelectionIsValid(self):
        self.container.attrs["NetworkSettings"]["Ports"] = {
            "80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}],
            "53/udp": [{"HostIp": "0.0.0.0", "HostPort": "53"}],
        }

        result = self.service.set_web_port("abc123", "80/tcp")

        self.assertEqual(result, "80/tcp")
        self.service.web_port_service.set_port.assert_called_once_with(
            "nginx",
            "80/tcp",
        )

    def test_set_web_path_ShouldPersistPath_WhenPathIsValid(self):
        self.service.web_path_service.set_path.return_value = "/admin/"

        result = self.service.set_web_path("abc123", "/admin/")

        self.assertEqual(result, "/admin/")
        self.service.web_path_service.set_path.assert_called_once_with(
            "nginx",
            "/admin/",
        )

    def test_set_web_port_ShouldRejectUnpublishedOrUdpPort_WhenSelectionIsInvalid(self):
        self.container.attrs["NetworkSettings"]["Ports"] = {
            "80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}],
            "53/udp": [{"HostIp": "0.0.0.0", "HostPort": "53"}],
        }

        for port in ("443/tcp", "53/udp"):
            with self.subTest(port=port):
                with self.assertRaises(ValueError):
                    self.service.set_web_port("abc123", port)

        self.service.web_port_service.set_port.assert_not_called()


if __name__ == "__main__":
    unittest.main()
