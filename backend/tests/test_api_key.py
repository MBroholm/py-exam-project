import unittest
from unittest.mock import patch

from app import create_app
from app.routes import auth as auth_routes
from app.routes import containers as container_routes


class TestApiKeyAuthentication(unittest.TestCase):
    def setUp(self):
        with patch("app.routes.auth.admin_auth_service.initialize_setup"):
            self.app = create_app()
        self.app.config["API_KEY"] = "test-api-key"
        self.client = self.app.test_client()

    def test_api_ShouldRejectRequest_WhenApiKeyIsMissing(self):
        response = self.client.get("/containers")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json, {"error": "Valid API key required"})

    def test_api_ShouldRejectRequest_WhenApiKeyIsInvalid(self):
        response = self.client.get(
            "/containers",
            headers={"X-API-Key": "wrong-key"},
        )

        self.assertEqual(response.status_code, 401)

    def test_api_ShouldRejectIconRequest_WhenApiKeyIsMissing(self):
        response = self.client.get("/icons/default.svg")

        self.assertEqual(response.status_code, 401)

    def test_api_ShouldRejectAuthRequest_WhenApiKeyIsMissing(self):
        response = self.client.get("/auth/status")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json, {"error": "Valid API key required"})

    @patch.object(auth_routes.admin_auth_service, "allow_login_attempt")
    def test_api_ShouldCheckApiKeyBeforeLoginRoute_WhenLoginKeyIsMissing(
        self,
        mock_allow_login_attempt,
    ):
        response = self.client.post(
            "/auth/login",
            json={"password": "incorrect-password"},
        )

        self.assertEqual(response.status_code, 401)
        mock_allow_login_attempt.assert_not_called()

    @patch.object(container_routes.docker_service, "get_containers", return_value=[])
    def test_api_ShouldAllowRequest_WhenApiKeyIsValid(self, mock_get_containers):
        response = self.client.get(
            "/containers",
            headers={"X-API-Key": "test-api-key"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, [])
        mock_get_containers.assert_called_once_with()

    def test_api_ShouldRejectRequest_WhenApiKeyIsNotConfigured(self):
        self.app.config["API_KEY"] = ""

        response = self.client.get(
            "/containers",
            headers={"X-API-Key": "test-api-key"},
        )

        self.assertEqual(response.status_code, 401)

    def test_health_ShouldRemainPublic_WhenApiKeyIsNotConfigured(self):
        self.app.config["API_KEY"] = ""

        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
