import unittest
from unittest.mock import patch

import requests

from api.client import (
    REQUEST_TIMEOUT,
    fetch_icon_image,
    set_web_path,
    set_web_port,
)


class TestFetchIconImage(unittest.TestCase):
    @patch("api.client.requests.get")
    def test_fetch_icon_image_ShouldPreserveCustomPathNamespace(self, mock_get):
        mock_get.return_value.headers = {"Content-Type": "image/svg+xml"}
        mock_get.return_value.text = "<svg></svg>"

        result = fetch_icon_image("custom/custom.svg")

        self.assertEqual(result, "<svg></svg>")
        self.assertTrue(
            mock_get.call_args.args[0].endswith("/icons/custom/custom.svg")
        )

    @patch("api.client.requests.get", side_effect=requests.Timeout)
    def test_fetch_icon_image_ShouldReturnNoneAndUseFiniteTimeout_WhenRequestTimesOut(
        self,
        mock_get,
    ):
        with self.assertLogs("api.client", level="WARNING"):
            result = fetch_icon_image("custom.svg")

        self.assertIsNone(result)
        self.assertEqual(mock_get.call_args.kwargs["timeout"], REQUEST_TIMEOUT)

    @patch("api.client.requests.get")
    def test_fetch_icon_image_ShouldReturnNone_WhenResponseIsAnError(self, mock_get):
        mock_get.return_value.raise_for_status.side_effect = requests.HTTPError

        with self.assertLogs("api.client", level="WARNING"):
            result = fetch_icon_image("custom.svg")

        self.assertIsNone(result)

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.requests.put")
    def test_set_web_port_ShouldSendSelectedContainerPort(self, mock_put):
        mock_put.return_value.json.return_value = {"web_port": "8096/tcp"}

        result = set_web_port("abc123", "8096/tcp")

        self.assertEqual(result, {"web_port": "8096/tcp"})
        mock_put.assert_called_once_with(
            "http://api.test/containers/abc123/web-port",
            json={"port": "8096/tcp"},
            timeout=REQUEST_TIMEOUT,
        )
        mock_put.return_value.raise_for_status.assert_called_once()

    @patch("api.client.BASE_URL", "http://api.test")
    @patch("api.client.requests.put")
    def test_set_web_path_ShouldSendPathAndFiniteTimeout(self, mock_put):
        mock_put.return_value.json.return_value = {"web_path": "/admin/"}

        result = set_web_path("abc123", "/admin/")

        self.assertEqual(result, {"web_path": "/admin/"})
        mock_put.assert_called_once_with(
            "http://api.test/containers/abc123/web-path",
            json={"path": "/admin/"},
            timeout=REQUEST_TIMEOUT,
        )
        mock_put.return_value.raise_for_status.assert_called_once()


if __name__ == "__main__":
    unittest.main()
