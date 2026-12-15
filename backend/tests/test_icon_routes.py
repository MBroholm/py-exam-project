from io import BytesIO
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app
from app.routes import containers as container_routes
from app.services.icon_service import IconService


class TestIconFileRoute(unittest.TestCase):
    def test_get_icon_file_ShouldServeBundledAndCustomAssets_FromSeparateDirectories(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir) / "defaults"
            user_data_dir = Path(temp_dir) / "user-data"
            icons_dir = data_dir / "icons"
            custom_icons_dir = user_data_dir / "icons"
            icons_dir.mkdir(parents=True)
            custom_icons_dir.mkdir(parents=True)
            (icons_dir / "shared.svg").write_bytes(b"<svg>default</svg>")
            (custom_icons_dir / "shared.svg").write_bytes(b"<svg>custom</svg>")

            previous_service = container_routes.icon_service
            container_routes.icon_service = IconService(data_dir, user_data_dir)
            default_response = None
            custom_response = None
            try:
                with patch("app.routes.auth.admin_auth_service.initialize_setup"):
                    app = create_app()
                app.config["API_KEY"] = "test-api-key"
                client = app.test_client()
                default_response = client.get(
                    "/icons/shared.svg",
                    headers={"X-API-Key": "test-api-key"},
                )
                custom_response = client.get(
                    "/icons/custom/shared.svg",
                    headers={"X-API-Key": "test-api-key"},
                )

                self.assertEqual(default_response.status_code, 200)
                self.assertEqual(default_response.data, b"<svg>default</svg>")
                self.assertEqual(custom_response.status_code, 200)
                self.assertEqual(custom_response.data, b"<svg>custom</svg>")
                self.assertTrue(
                    custom_response.content_type.startswith("image/svg+xml")
                )
            finally:
                if default_response is not None:
                    default_response.close()
                if custom_response is not None:
                    custom_response.close()
                container_routes.icon_service = previous_service


class TestCustomIconRoutes(unittest.TestCase):
    def setUp(self):
        with patch("app.routes.auth.admin_auth_service.initialize_setup"):
            app = create_app()
        app.config["API_KEY"] = "test-api-key"
        self.client = app.test_client()

    @patch.object(
        container_routes.docker_service,
        "set_custom_icon",
        return_value="custom/uploaded-abc.png",
    )
    def test_set_container_icon_ShouldUploadFile(self, mock_set_icon):
        content = b"\x89PNG\r\n\x1a\nicon"

        response = self.client.put(
            "/containers/abc123/icon",
            data={"icon": (BytesIO(content), "my-icon.png")},
            content_type="multipart/form-data",
            headers={"X-API-Key": "test-api-key"},
        )

        try:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json, {"icon": "custom/uploaded-abc.png"})
            mock_set_icon.assert_called_once_with("abc123", "my-icon.png", content)
        finally:
            response.close()

    def test_set_container_icon_ShouldRejectMissingOrOversizedFile(self):
        missing = self.client.put(
            "/containers/abc123/icon",
            data={},
            content_type="multipart/form-data",
            headers={"X-API-Key": "test-api-key"},
        )
        with patch.object(container_routes, "MAX_CUSTOM_ICON_SIZE", 4):
            oversized = self.client.put(
                "/containers/abc123/icon",
                data={"icon": (BytesIO(b"large"), "large.png")},
                content_type="multipart/form-data",
                headers={"X-API-Key": "test-api-key"},
            )

        try:
            self.assertEqual(missing.status_code, 400)
            self.assertEqual(oversized.status_code, 413)
        finally:
            missing.close()
            oversized.close()

    @patch.object(
        container_routes.docker_service,
        "set_custom_icon",
        side_effect=ValueError("Icon contents do not match the file extension"),
    )
    def test_set_container_icon_ShouldRejectInvalidImageContent(self, mock_set_icon):
        response = self.client.put(
            "/containers/abc123/icon",
            data={"icon": (BytesIO(b"not an image"), "icon.png")},
            content_type="multipart/form-data",
            headers={"X-API-Key": "test-api-key"},
        )

        try:
            self.assertEqual(response.status_code, 400)
            self.assertEqual(
                response.json["error"],
                "Icon contents do not match the file extension",
            )
            mock_set_icon.assert_called_once()
        finally:
            response.close()

    @patch.object(container_routes.docker_service, "clear_custom_icon")
    def test_clear_container_icon_ShouldRemoveCustomIcon(self, mock_clear_icon):
        response = self.client.delete(
            "/containers/abc123/icon",
            headers={"X-API-Key": "test-api-key"},
        )

        try:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json, {"icon": None})
            mock_clear_icon.assert_called_once_with("abc123")
        finally:
            response.close()


if __name__ == "__main__":
    unittest.main()
