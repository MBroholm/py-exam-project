import os
import unittest
from unittest.mock import patch

import requests
from api.client import (
    REQUEST_TIMEOUT,
    clear_container_icon,
    fetch_icon_image,
    get_admin_auth_status,
    get_containers,
    restart_container,
    set_container_hidden,
    set_web_path,
    set_web_port,
    setup_admin_password,
    upload_container_icon,
    verify_admin_password,
)


class TestFetchIconImage(unittest.TestCase):
    def setUp(self):
        self.api_key_patch = patch.dict(os.environ, {"API_KEY": "test-api-key"})
        self.api_key_patch.start()

    def tearDown(self):
        self.api_key_patch.stop()

    @patch("api.client.http_client.request")
    def test_fetch_icon_image_ShouldPreserveCustomPathNamespaceAndApiKey(
        self,
        mock_request,
    ):
        mock_request.return_value.headers = {"Content-Type": "image/svg+xml"}
        mock_request.return_value.text = "<svg></svg>"

        result = fetch_icon_image("custom/custom.svg")

        self.assertEqual(result, "<svg></svg>")
        self.assertTrue(
            mock_request.call_args.args[1].endswith("/icons/custom/custom.svg")
        )
        self.assertEqual(
            mock_request.call_args.kwargs["headers"]["X-API-Key"],
            "test-api-key",
        )

    @patch("api.client.http_client.request", side_effect=requests.Timeout)
    def test_fetch_icon_image_ShouldReturnNoneAndUseFiniteTimeout_WhenRequestTimesOut(
        self,
        mock_request,
    ):
        with self.assertLogs("api.client", level="WARNING"):
            result = fetch_icon_image("custom.svg")

        self.assertIsNone(result)
        self.assertEqual(mock_request.call_args.kwargs["timeout"], REQUEST_TIMEOUT)

    @patch("api.client.http_client.request")
    def test_fetch_icon_image_ShouldReturnNone_WhenResponseIsAnError(
        self,
        mock_request,
    ):
        mock_request.return_value.raise_for_status.side_effect = requests.HTTPError

        with self.assertLogs("api.client", level="WARNING"):
            result = fetch_icon_image("custom.svg")

        self.assertIsNone(result)

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_set_web_port_ShouldSendSelectedContainerPortAndApiKey(self, mock_request):
        mock_request.return_value.json.return_value = {"web_port": "8096/tcp"}

        result = set_web_port("abc123", "8096/tcp")

        self.assertEqual(result, {"web_port": "8096/tcp"})
        mock_request.assert_called_once_with(
            "PUT",
            "http://api.test/containers/abc123/web-port",
            json={"port": "8096/tcp"},
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )
        mock_request.return_value.raise_for_status.assert_called_once()

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_set_web_path_ShouldSendPathAndFiniteTimeout(self, mock_request):
        mock_request.return_value.json.return_value = {"web_path": "/admin/"}

        result = set_web_path("abc123", "/admin/")

        self.assertEqual(result, {"web_path": "/admin/"})
        mock_request.assert_called_once_with(
            "PUT",
            "http://api.test/containers/abc123/web-path",
            json={"path": "/admin/"},
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )
        mock_request.return_value.raise_for_status.assert_called_once()

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_set_container_hidden_ShouldSendVisibilityAndFiniteTimeout(
        self,
        mock_request,
    ):
        mock_request.return_value.json.return_value = {"hidden": True}

        result = set_container_hidden("abc123", True)

        self.assertEqual(result, {"hidden": True})
        mock_request.assert_called_once_with(
            "PUT",
            "http://api.test/containers/abc123/hidden",
            json={"hidden": True},
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_upload_container_icon_ShouldSendMultipartFileAndFiniteTimeout(
        self,
        mock_request,
    ):
        mock_request.return_value.json.return_value = {"icon": "custom/icon.png"}
        content = b"\x89PNG\r\n\x1a\nicon"

        result = upload_container_icon("abc123", "icon.png", content)

        self.assertEqual(result, {"icon": "custom/icon.png"})
        mock_request.assert_called_once_with(
            "PUT",
            "http://api.test/containers/abc123/icon",
            files={"icon": ("icon.png", content)},
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_clear_container_icon_ShouldSendDeleteRequest(self, mock_request):
        mock_request.return_value.json.return_value = {"icon": None}

        result = clear_container_icon("abc123")

        self.assertEqual(result, {"icon": None})
        mock_request.assert_called_once_with(
            "DELETE",
            "http://api.test/containers/abc123/icon",
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )

    @patch("api.client.http_client.request")
    def test_get_containers_ShouldRequireApiKey_WhenKeyIsMissing(self, mock_request):
        with patch.dict(os.environ, {"API_KEY": ""}):
            with self.assertRaisesRegex(RuntimeError, "API_KEY"):
                get_containers()

        mock_request.assert_not_called()

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_get_containers_ShouldUseFiniteTimeout(self, mock_request):
        mock_request.return_value.json.return_value = []

        result = get_containers()

        self.assertEqual(result, [])
        mock_request.assert_called_once_with(
            "GET",
            "http://api.test/containers",
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_restart_container_ShouldUseFiniteTimeout(self, mock_request):
        mock_request.return_value.json.return_value = {"message": "Container restarted"}

        result = restart_container("abc123")

        self.assertEqual(result, {"message": "Container restarted"})
        mock_request.assert_called_once_with(
            "POST",
            "http://api.test/containers/abc123/restart",
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_get_admin_auth_status_ShouldSendApiKeyAndFiniteTimeout(self, mock_request):
        mock_request.return_value.json.return_value = {"configured": False}

        result = get_admin_auth_status()

        self.assertEqual(result, {"configured": False})
        mock_request.assert_called_once_with(
            "GET",
            "http://api.test/auth/status",
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_setup_admin_password_ShouldSendTokenAndPassword(self, mock_request):
        mock_request.return_value.json.return_value = {"configured": True}

        result = setup_admin_password("one-time-token", "long-password")

        self.assertEqual(result, {"configured": True})
        mock_request.assert_called_once_with(
            "POST",
            "http://api.test/auth/setup",
            json={"setup_token": "one-time-token", "password": "long-password"},
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_setup_admin_password_ShouldReturnServiceValidationError(
        self, mock_request
    ):
        mock_request.return_value.status_code = 403
        mock_request.return_value.json.return_value = {"error": "Invalid setup token"}

        result = setup_admin_password("wrong-token", "long-password")

        self.assertEqual(result, {"error": "Invalid setup token"})
        mock_request.return_value.raise_for_status.assert_not_called()

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_verify_admin_password_ShouldReturnTrue_WhenCredentialsAreValid(
        self,
        mock_request,
    ):
        mock_request.return_value.json.return_value = {"authenticated": True}

        self.assertTrue(verify_admin_password("long-password"))
        mock_request.assert_called_once_with(
            "POST",
            "http://api.test/auth/login",
            json={"password": "long-password"},
            timeout=REQUEST_TIMEOUT,
            headers={"X-API-Key": "test-api-key"},
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_verify_admin_password_ShouldReturnFalse_WhenPasswordIsInvalid(
        self,
        mock_request,
    ):
        mock_request.return_value.status_code = 401

        self.assertFalse(verify_admin_password("wrong-password"))
        mock_request.return_value.raise_for_status.assert_not_called()

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_verify_admin_password_ShouldExplainRetryDelay_WhenRateLimited(
        self,
        mock_request,
    ):
        mock_request.return_value.status_code = 429
        mock_request.return_value.headers = {"Retry-After": "42"}

        with self.assertRaisesRegex(requests.HTTPError, "42 seconds"):
            verify_admin_password("password")

        mock_request.return_value.raise_for_status.assert_not_called()


if __name__ == "__main__":
    unittest.main()
