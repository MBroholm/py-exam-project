import tempfile
import unittest
from pathlib import Path

from app import create_app
from app.routes import containers as container_routes
from app.services.icon_service import IconService


class TestIconFileRoute(unittest.TestCase):
    def test_get_icon_file_ShouldReturnSvg_WhenSvgAssetExists(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            icons_dir = Path(temp_dir) / "icons"
            icons_dir.mkdir()
            (icons_dir / "custom.svg").write_bytes(b"<svg></svg>")

            previous_service = container_routes.icon_service
            container_routes.icon_service = IconService(temp_dir)
            response = None
            try:
                response = create_app().test_client().get("/icons/custom.svg")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data, b"<svg></svg>")
                self.assertTrue(response.content_type.startswith("image/svg+xml"))
            finally:
                if response is not None:
                    response.close()
                container_routes.icon_service = previous_service

if __name__ == "__main__":
    unittest.main()
