import json
import os
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from app.services.icon_service import MAX_CUSTOM_ICON_SIZE, IconService


class TestIconService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temp_dir.name) / "defaults"
        self.user_data_dir = Path(self.temp_dir.name) / "user-data"
        self.data_dir.mkdir()
        self.user_data_dir.mkdir()
        self.custom_icons_path = self.user_data_dir / "custom_icons.json"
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
        self.custom_icons_path.write_text(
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
        self.custom_icons_path.write_text(
            json.dumps({"media": "../custom.png"}),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            self.service.get_icon("jellyfin/jellyfin:latest", "media")

    def test_get_icon_ShouldReturnImageDefaultAndLogError_WhenConfiguredIconIsMissing(self):
        self.custom_icons_path.write_text(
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
        self.custom_icons_path.write_text(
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

    def test_set_custom_icon_ShouldPersistReplaceAndClearUploadedIcon(self):
        first_content = b"\x89PNG\r\n\x1a\nfirst image"
        second_content = b"\x89PNG\r\n\x1a\nsecond image"

        first_icon = self.service.set_custom_icon(
            "media",
            "first.png",
            first_content,
        )
        first_path = self.service.custom_icons_dir / first_icon.removeprefix("custom/")
        self.assertEqual(first_path.read_bytes(), first_content)
        self.assertEqual(self.service.get_custom_icon("media"), first_icon)

        second_icon = self.service.set_custom_icon(
            "media",
            "second.png",
            second_content,
        )
        second_path = self.service.custom_icons_dir / second_icon.removeprefix("custom/")
        self.assertFalse(first_path.exists())
        self.assertEqual(second_path.read_bytes(), second_content)
        self.assertEqual(self.service.get_custom_icon("media"), second_icon)

        self.service.clear_custom_icon("media")

        self.assertIsNone(self.service.get_custom_icon("media"))
        self.assertFalse(second_path.exists())

    def test_clear_custom_icon_ShouldKeepFileReferencedByAnotherContainer(self):
        icon = self.service.set_custom_icon(
            "media",
            "icon.png",
            b"\x89PNG\r\n\x1a\nimage",
        )
        filename = icon.removeprefix("custom/")
        self.service.custom_icons_store.set("other", filename)
        icon_path = self.service.custom_icons_dir / filename

        self.service.clear_custom_icon("media")

        self.assertTrue(icon_path.exists())
        self.service.clear_custom_icon("other")
        self.assertFalse(icon_path.exists())

    def test_set_custom_icon_ShouldSerializeConcurrentReplacements_WhenSameContainer(self):
        self.service.set_custom_icon(
            "media",
            "original.png",
            b"\x89PNG\r\n\x1a\noriginal",
        )
        original_get = self.service.custom_icons_store.get
        active_gets = 0
        max_active_gets = 0
        counter_lock = threading.Lock()

        def delayed_get(container_name):
            nonlocal active_gets, max_active_gets
            with counter_lock:
                active_gets += 1
                max_active_gets = max(max_active_gets, active_gets)
            time.sleep(0.05)
            try:
                return original_get(container_name)
            finally:
                with counter_lock:
                    active_gets -= 1

        start_together = threading.Barrier(3)

        def replace_icon(filename, content):
            start_together.wait()
            return self.service.set_custom_icon("media", filename, content)

        with patch.object(
            self.service.custom_icons_store,
            "get",
            side_effect=delayed_get,
        ):
            with ThreadPoolExecutor(max_workers=2) as executor:
                first = executor.submit(
                    replace_icon,
                    "first.png",
                    b"\x89PNG\r\n\x1a\nfirst",
                )
                second = executor.submit(
                    replace_icon,
                    "second.png",
                    b"\x89PNG\r\n\x1a\nsecond",
                )
                start_together.wait()
                uploaded_icons = {
                    first.result(),
                    second.result(),
                }

        self.assertEqual(max_active_gets, 1)
        stored_icon = self.service.custom_icons_store.get("media")
        self.assertIn(f"custom/{stored_icon}", uploaded_icons)
        self.assertEqual(
            {path.name for path in self.service.custom_icons_dir.glob("uploaded-*")},
            {stored_icon},
        )

    def test_set_custom_icon_ShouldPreservePreviousIcon_WhenMappingSaveFails(self):
        previous_icon = self.service.set_custom_icon(
            "media",
            "previous.png",
            b"\x89PNG\r\n\x1a\nprevious",
        )
        previous_name = previous_icon.removeprefix("custom/")
        previous_path = self.service.custom_icons_dir / previous_name

        with patch.object(
            self.service.custom_icons_store,
            "set",
            side_effect=OSError("mapping failure"),
        ):
            with self.assertRaisesRegex(OSError, "mapping failure"):
                self.service.set_custom_icon(
                    "media",
                    "replacement.png",
                    b"\x89PNG\r\n\x1a\nreplacement",
                )

        self.assertEqual(self.service.get_custom_icon("media"), previous_icon)
        self.assertTrue(previous_path.is_file())
        self.assertEqual(
            {path.name for path in self.service.custom_icons_dir.glob("uploaded-*")},
            {previous_name},
        )

    def test_set_custom_icon_ShouldRemovePartialFile_WhenWritingFails(self):
        previous_icon = self.service.set_custom_icon(
            "media",
            "previous.png",
            b"\x89PNG\r\n\x1a\nprevious",
        )
        previous_name = previous_icon.removeprefix("custom/")
        previous_path = self.service.custom_icons_dir / previous_name
        original_write_bytes = Path.write_bytes

        def write_partial_file_then_fail(path, content):
            if path.parent == self.service.custom_icons_dir:
                original_write_bytes(path, content[:8])
                raise OSError("disk full")
            return original_write_bytes(path, content)

        with patch.object(Path, "write_bytes", new=write_partial_file_then_fail):
            with self.assertRaisesRegex(OSError, "disk full"):
                self.service.set_custom_icon(
                    "media",
                    "replacement.png",
                    b"\x89PNG\r\n\x1a\nreplacement",
                )

        self.assertEqual(self.service.get_custom_icon("media"), previous_icon)
        self.assertTrue(previous_path.is_file())
        self.assertEqual(
            {path.name for path in self.service.custom_icons_dir.glob("uploaded-*")},
            {previous_name},
        )

    def test_set_custom_icon_ShouldRejectUnsupportedOrInvalidUploads(self):
        invalid_uploads = (
            ("icon.svg", b"<svg></svg>"),
            ("icon.png", b"not a PNG"),
            ("icon.png", b"\x89PNG\r\n\x1a\n" + b"x" * (MAX_CUSTOM_ICON_SIZE + 1)),
        )

        for filename, content in invalid_uploads:
            with self.subTest(filename=filename, size=len(content)):
                with self.assertRaises(ValueError):
                    self.service.set_custom_icon("media", filename, content)


if __name__ == "__main__":
    unittest.main()
