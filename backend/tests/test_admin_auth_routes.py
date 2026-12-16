import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app
from app.routes import auth as auth_routes
from app.services.admin_auth_service import AdminAuthService, MAX_LOGIN_ATTEMPTS


class TestAdminAuthRoutes(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        AdminAuthService._login_attempt_timestamps = []
        self.previous_auth_service = auth_routes.admin_auth_service
        auth_routes.admin_auth_service = AdminAuthService(
            Path(self.temp_dir.name)
        )
        with self.assertLogs(
            "app.services.admin_auth_service",
            level="WARNING",
        ) as logs:
            app = create_app()
        self.setup_token = logs.output[0].split(
            "One-time setup token: ",
            1,
        )[1]
        app.config["API_KEY"] = "test-api-key"
        self.client = app.test_client()
        self.client.environ_base["HTTP_X_API_KEY"] = "test-api-key"

    def tearDown(self):
        auth_routes.admin_auth_service = self.previous_auth_service
        self.temp_dir.cleanup()

    def test_auth_status_ShouldRejectRequest_WhenApiKeyIsMissing(self):
        response = self.client.get(
            "/auth/status",
            headers={"X-API-Key": ""},
        )

        self.assertEqual(response.status_code, 401)

    def test_auth_routes_ShouldSetUpAndVerifyPassword_WhenTokenIsValid(self):
        status_response = self.client.get("/auth/status")
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.json, {"configured": False})

        setup_response = self.client.post(
            "/auth/setup",
            json={
                "setup_token": self.setup_token,
                "password": "a-long-admin-passphrase",
            },
        )
        login_response = self.client.post(
            "/auth/login",
            json={"password": "a-long-admin-passphrase"},
        )
        invalid_login_response = self.client.post(
            "/auth/login",
            json={"password": "incorrect-password"},
        )

        self.assertEqual(setup_response.status_code, 200)
        self.assertEqual(setup_response.json, {"configured": True})
        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(login_response.json, {"authenticated": True})
        self.assertEqual(invalid_login_response.status_code, 401)

    def test_setup_admin_password_ShouldRejectInvalidPassword(self):
        with patch.object(
            auth_routes.admin_auth_service,
            "set_password",
            side_effect=ValueError("Password must be between 12 and 1024 characters"),
        ) as mock_set_password:
            response = self.client.post(
                "/auth/setup",
                json={"setup_token": "token", "password": "short"},
            )

        self.assertEqual(response.status_code, 400)
        self.assertIn("between 12 and 1024 characters", response.json["error"])
        mock_set_password.assert_called_once_with("token", "short")

    def test_login_admin_ShouldLimitPasswordChecks_WhenAttemptWindowIsFull(self):
        with patch.object(
            auth_routes.admin_auth_service,
            "verify_password",
            return_value=False,
        ) as mock_verify_password:
            for _ in range(MAX_LOGIN_ATTEMPTS):
                response = self.client.post(
                    "/auth/login",
                    json={"password": "incorrect-password"},
                )
                self.assertEqual(response.status_code, 401)

            limited_response = self.client.post(
                "/auth/login",
                json={"password": "incorrect-password"},
            )

        self.assertEqual(limited_response.status_code, 429)
        self.assertIn("Retry-After", limited_response.headers)
        self.assertEqual(mock_verify_password.call_count, MAX_LOGIN_ATTEMPTS)

    def test_login_admin_ShouldNotCountMalformedRequest(self):
        with patch.object(
            auth_routes.admin_auth_service,
            "allow_login_attempt",
        ) as mock_allow_attempt:
            response = self.client.post("/auth/login", json={})

        self.assertEqual(response.status_code, 400)
        mock_allow_attempt.assert_not_called()


if __name__ == "__main__":
    unittest.main()
