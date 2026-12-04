import json
import tempfile
import unittest
from pathlib import Path

from app.services.web_port_service import WebPortService


class TestWebPortService(unittest.TestCase):
    def test_set_port_ShouldPersistAndRemoveContainerOverride_WhenUpdated(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            service = WebPortService(Path(temp_dir))

            service.set_port("jellyfin", "8096/tcp")
            self.assertEqual(service.get_port("jellyfin"), "8096/tcp")
            self.assertEqual(
                json.loads((Path(temp_dir) / "web_ports.json").read_text()),
                {"jellyfin": "8096/tcp"},
            )

            service.set_port("jellyfin", None)
            self.assertIsNone(service.get_port("jellyfin"))

    def test_get_port_ShouldRaiseTypeError_WhenStoredConfigIsNotAnObject(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "web_ports.json"
            config_path.write_text("[]")
            service = WebPortService(Path(temp_dir))

            with self.assertRaises(TypeError):
                service.get_port("jellyfin")


if __name__ == "__main__":
    unittest.main()
