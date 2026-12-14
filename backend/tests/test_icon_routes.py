import tempfile
import unittest
from pathlib import Path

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

if __name__ == "__main__":
    unittest.main()
