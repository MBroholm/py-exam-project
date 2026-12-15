import unittest
from unittest.mock import patch

from app import create_app
from app.routes import containers as container_routes


class TestWebPortRoute(unittest.TestCase):
    def setUp(self):
        with patch("app.routes.auth.admin_auth_service.initialize_setup"):
            app = create_app()
        app.config["API_KEY"] = "test-api-key"
        self.client = app.test_client()
        self.client.environ_base["HTTP_X_API_KEY"] = "test-api-key"

    @patch.object(container_routes.docker_service, "set_web_port")
    def test_set_web_port_ShouldPersistSelection_WhenPortIsValid(self, mock_set_port):
        response = self.client.put(
            "/containers/abc123/web-port",
            json={"port": "8096/tcp"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"web_port": "8096/tcp"})
        mock_set_port.assert_called_once_with("abc123", "8096/tcp")

    @patch.object(container_routes.docker_service, "set_web_port")
    def test_set_web_port_ShouldClearSelection_WhenPortIsNull(self, mock_set_port):
        response = self.client.put(
            "/containers/abc123/web-port",
            json={"port": None},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"web_port": None})
        mock_set_port.assert_called_once_with("abc123", None)

    def test_set_web_port_ShouldRejectMalformedPayload_WhenPortFieldIsMissing(self):
        response = self.client.put("/containers/abc123/web-port", json={})

        self.assertEqual(response.status_code, 400)
        self.assertIn("port field", response.json["error"])

    @patch.object(
        container_routes.docker_service,
        "set_web_port",
        side_effect=ValueError("Web port must be a published TCP container port"),
    )
    def test_set_web_port_ShouldRejectUnpublishedPort(self, mock_set_port):
        response = self.client.put(
            "/containers/abc123/web-port",
            json={"port": "8080/tcp"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("published TCP", response.json["error"])
        mock_set_port.assert_called_once_with("abc123", "8080/tcp")


class TestWebPathRoute(unittest.TestCase):
    def setUp(self):
        with patch("app.routes.auth.admin_auth_service.initialize_setup"):
            app = create_app()
        app.config["API_KEY"] = "test-api-key"
        self.client = app.test_client()
        self.client.environ_base["HTTP_X_API_KEY"] = "test-api-key"

    @patch.object(
        container_routes.docker_service,
        "set_web_path",
        return_value="/admin/",
    )
    def test_set_web_path_ShouldPersistPath_WhenPathIsValid(self, mock_set_path):
        response = self.client.put(
            "/containers/abc123/web-path",
            json={"path": "/admin/"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"web_path": "/admin/"})
        mock_set_path.assert_called_once_with("abc123", "/admin/")

    @patch.object(
        container_routes.docker_service,
        "set_web_path",
        side_effect=ValueError("Web path must start with a single slash"),
    )
    def test_set_web_path_ShouldRejectInvalidPath(self, mock_set_path):
        response = self.client.put(
            "/containers/abc123/web-path",
            json={"path": "https://example.test/admin/"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("single slash", response.json["error"])
        mock_set_path.assert_called_once_with(
            "abc123",
            "https://example.test/admin/",
        )


class TestContainerVisibilityRoute(unittest.TestCase):
    def setUp(self):
        with patch("app.routes.auth.admin_auth_service.initialize_setup"):
            app = create_app()
        app.config["API_KEY"] = "test-api-key"
        self.client = app.test_client()
        self.client.environ_base["HTTP_X_API_KEY"] = "test-api-key"

    @patch.object(container_routes.docker_service, "set_container_hidden", return_value=True)
    def test_set_container_hidden_ShouldHideContainer_WhenEnabled(self, mock_set_hidden):
        response = self.client.put(
            "/containers/abc123/hidden",
            json={"hidden": True},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"hidden": True})
        mock_set_hidden.assert_called_once_with("abc123", True)

    def test_set_container_hidden_ShouldRejectMissingOrNonBooleanValue(self):
        for payload in ({}, {"hidden": "true"}, {"hidden": 1}):
            with self.subTest(payload=payload):
                response = self.client.put(
                    "/containers/abc123/hidden",
                    json=payload,
                )

                self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
