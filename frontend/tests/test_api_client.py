import unittest
from unittest.mock import patch

import requests
from api.client import (
    CONTAINER_ACTION_TIMEOUT,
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
    start_container,
    stop_container,
    upload_container_icon,
    verify_admin_password,
)


class TestFetchIconImage(unittest.TestCase):
    @patch("api.client.BASE_URL", "http://api.test")
    def test_start_and_stop_ShouldPostAndPropagateFailures(self):
        for action, operation, timeout in (
            ("start", start_container, REQUEST_TIMEOUT),
            ("stop", stop_container, CONTAINER_ACTION_TIMEOUT),
        ):
            with self.subTest(action=action), patch("api.client.http_client.request") as request:
                request.return_value.json.return_value = {"message": "done"}
                self.assertEqual(operation("abc123"), {"message": "done"})
                request.assert_called_once_with(
                    "POST", f"http://api.test/containers/abc123/{action}", timeout=timeout
                )
                request.return_value.raise_for_status.assert_called_once()
                request.return_value.raise_for_status.side_effect = requests.HTTPError
                with self.assertRaises(requests.HTTPError):
                    operation("abc123")

    @patch("api.client.http_client.request")
    def test_fetch_icon_image_ShouldPreserveCustomPathNamespace(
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
    def test_set_web_port_ShouldSendSelectedContainerPort(self, mock_request):
        mock_request.return_value.json.return_value = {"web_port": "8096/tcp"}

        result = set_web_port("abc123", "8096/tcp")

        self.assertEqual(result, {"web_port": "8096/tcp"})
        mock_request.assert_called_once_with(
            "PUT",
            "http://api.test/containers/abc123/web-port",
            json={"port": "8096/tcp"},
            timeout=REQUEST_TIMEOUT,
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
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_get_containers_ShouldUseFiniteTimeout_WithoutApiKey(self, mock_request):
        mock_request.return_value.json.return_value = []

        result = get_containers()

        self.assertEqual(result, [])
        mock_request.assert_called_once_with(
            "GET",
            "http://api.test/containers",
            timeout=REQUEST_TIMEOUT,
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
            timeout=CONTAINER_ACTION_TIMEOUT,
        )

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.http_client.request")
    def test_get_admin_auth_status_ShouldUseFiniteTimeout(self, mock_request):
        mock_request.return_value.json.return_value = {"configured": False}

        result = get_admin_auth_status()

        self.assertEqual(result, {"configured": False})
        mock_request.assert_called_once_with(
            "GET",
            "http://api.test/auth/status",
            timeout=REQUEST_TIMEOUT,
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
