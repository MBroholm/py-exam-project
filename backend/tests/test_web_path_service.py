import json
import tempfile
import unittest
from pathlib import Path

from app.services.web_path_service import WebPathService


class TestWebPathService(unittest.TestCase):
    def test_set_path_ShouldPersistAndReturnCustomPath_WhenConfigured(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            service = WebPathService(Path(temp_dir))

            self.assertEqual(service.get_path("pihole"), "/")
            self.assertEqual(service.set_path("pihole", "/admin/"), "/admin/")
            self.assertEqual(service.get_path("pihole"), "/admin/")
            self.assertEqual(
                json.loads((Path(temp_dir) / "web_paths.json").read_text()),
                {"pihole": "/admin/"},
            )

    def test_set_path_ShouldRejectExternalOrTraversalPaths(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            service = WebPathService(Path(temp_dir))

            for path in (
                "admin/",
                "//example.test/admin/",
                "https://example.test/admin/",
                "/admin/?redirect=elsewhere",
                "/admin/../settings/",
                "/%2e%2e/settings/",
            ):
                with self.subTest(path=path):
                    with self.assertRaises(ValueError):
                        service.set_path("pihole", path)

    def test_set_path_ShouldRaiseTypeError_WhenPathIsNotAString(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            service = WebPathService(Path(temp_dir))

            for path in (None, 42, ["admin"]):
                with self.subTest(path=path):
                    with self.assertRaisesRegex(TypeError, "must be a string"):
                        service.set_path("pihole", path)


if __name__ == "__main__":
    unittest.main()
