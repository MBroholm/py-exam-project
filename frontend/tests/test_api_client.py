import unittest
from unittest.mock import patch

import requests

from api.client import ICON_REQUEST_TIMEOUT, fetch_icon_image


class TestFetchIconImage(unittest.TestCase):
    @patch("api.client.requests.get")
    def test_fetch_icon_image_ShouldPreserveCustomPathNamespace(self, mock_get):
        mock_get.return_value.headers = {"Content-Type": "image/svg+xml"}
        mock_get.return_value.text = "<svg></svg>"

        result = fetch_icon_image("file:custom/custom.svg")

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
            result = fetch_icon_image("file:custom.svg")

        self.assertIsNone(result)
        self.assertEqual(mock_get.call_args.kwargs["timeout"], ICON_REQUEST_TIMEOUT)

    @patch("api.client.requests.get")
    def test_fetch_icon_image_ShouldReturnNone_WhenResponseIsAnError(self, mock_get):
        mock_get.return_value.raise_for_status.side_effect = requests.HTTPError

        with self.assertLogs("api.client", level="WARNING"):
            result = fetch_icon_image("file:custom.svg")

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
