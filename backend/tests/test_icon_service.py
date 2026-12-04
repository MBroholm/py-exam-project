import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.services.icon_service import IconService


class TestIconService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temp_dir.name) / "defaults"
        self.user_data_dir = Path(self.temp_dir.name) / "user-data"
        self.data_dir.mkdir()
        self.user_data_dir.mkdir()
        self.icons_dir = self.data_dir / "icons"
        self.icons_dir.mkdir()
        (self.icons_dir / "jellyfin.svg").write_bytes(b"<svg></svg>")
        (self.icons_dir / "grafana.svg").write_bytes(b"<svg></svg>")
        (self.icons_dir / "default.svg").write_bytes(b"<svg></svg>")
        self.service = IconService(self.data_dir, self.user_data_dir)
        (self.data_dir / "default_icons.json").write_text(
            json.dumps(
                {
                    "grafana/grafana": "grafana.svg",
                    "jellyfin/jellyfin": "jellyfin.svg",
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_get_icon_ShouldReturnFileMappedIcon_WhenOverrideConfigIsMissing(self):
        self.assertEqual(
            self.service.get_icon("grafana/grafana:latest", "grafana"),
            "grafana.svg",
        )

    def test_get_icon_ShouldReturnBundledSvgIcon_WhenImageIsJellyfin(self):
        default_service = IconService()
        icon = default_service.get_icon("jellyfin/jellyfin:latest", "jellyfin")

        self.assertEqual(icon, "jellyfin.svg")
        self.assertTrue((default_service.icons_dir / "jellyfin.svg").is_file())

    def test_get_icon_ShouldRejectEmojiMapping_WhenDefaultCatalogContainsEmoji(self):
        self.service.default_icons_path.write_text(
            json.dumps({"grafana/grafana": "📊"}),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            self.service.get_icon("grafana/grafana:latest", "grafana")

    def test_get_icon_ShouldPreferContainerOverride_WhenImageHasDefault(self):
        icons_dir = self.service.custom_icons_dir
        icons_dir.mkdir()
        (icons_dir / "custom.svg").write_bytes(b"<svg></svg>")
        self.service.custom_icons_path.write_text(
            json.dumps({"media": "custom.svg"}),
            encoding="utf-8",
        )

        self.assertEqual(
            self.service.get_icon("jellyfin/jellyfin:latest", "media"),
            "custom/custom.svg",
        )

    def test_get_icon_ShouldReadCustomDataDirectoryFromEnvironment(self):
        icons_dir = self.user_data_dir / "icons"
        icons_dir.mkdir()
        (icons_dir / "custom.svg").write_bytes(b"<svg></svg>")
        (self.user_data_dir / "custom_icons.json").write_text(
            json.dumps({"media": "custom.svg"}),
            encoding="utf-8",
        )

        with patch.dict(
            os.environ,
            {"USER_DATA_DIR": str(self.user_data_dir)},
        ):
            service = IconService(self.data_dir)

        self.assertEqual(
            service.get_icon("jellyfin/jellyfin:latest", "media"),
            "custom/custom.svg",
        )

    def test_init_ShouldResolveRelativeUserDataDirectory_WhenConfigured(self):
        relative_dir = Path("relative-user-data")

        service = IconService(self.data_dir, relative_dir)

        self.assertEqual(service.user_data_dir, relative_dir.resolve())
        self.assertTrue(service.user_data_dir.is_absolute())

    def test_get_icon_ShouldRaiseValueError_WhenCustomFilenameTraversesParent(self):
        self.service.custom_icons_path.write_text(
            json.dumps({"media": "../custom.png"}),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            self.service.get_icon("jellyfin/jellyfin:latest", "media")

    def test_get_icon_ShouldReturnImageDefaultAndLogError_WhenConfiguredIconIsMissing(self):
        self.service.custom_icons_path.write_text(
            json.dumps({"media": "missing.svg"}),
            encoding="utf-8",
        )

        with self.assertLogs("app.services.icon_service", level="ERROR") as logs:
            icon = self.service.get_icon("jellyfin/jellyfin:latest", "media")

        self.assertEqual(icon, "jellyfin.svg")
        self.assertIn("missing.svg", logs.output[0])

    def test_get_icon_ShouldUseUpdatedDefaultMapping_WhenCatalogChanges(self):
        default_icons_path = self.data_dir / "default_icons.json"
        default_icons_path.write_text(
            json.dumps({"nginx": "default.svg"}),
            encoding="utf-8",
        )
        self.assertEqual(
            self.service.get_icon("nginx:latest", "proxy"),
            "default.svg",
        )

        default_icons_path.write_text(
            json.dumps({"nginx": "nginx.svg"}),
            encoding="utf-8",
        )

        self.assertEqual(
            self.service.get_icon("nginx:latest", "proxy"),
            "nginx.svg",
        )

    def test_get_icon_ShouldUseCustomIcon_WhenConfigAndFileAreAdded(self):
        self.assertEqual(
            self.service.get_icon("grafana/grafana:latest", "dashboard"),
            "grafana.svg",
        )

        icons_dir = self.service.custom_icons_dir
        icons_dir.mkdir()
        (icons_dir / "dashboard.svg").write_bytes(b"<svg></svg>")
        self.service.custom_icons_path.write_text(
            json.dumps({"dashboard": "dashboard.svg"}),
            encoding="utf-8",
        )

        self.assertEqual(
            self.service.get_icon("grafana/grafana:latest", "dashboard"),
            "custom/dashboard.svg",
        )

    def test_get_icon_ShouldUseGenericIcon_WhenDefaultCatalogIsMissing(self):
        (self.data_dir / "default_icons.json").unlink()

        self.assertEqual(
            self.service.get_icon("unknown/image:latest", "unknown"),
            "default.svg",
        )


if __name__ == "__main__":
    unittest.main()
