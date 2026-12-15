import json
import logging
import threading
from pathlib import Path
from uuid import uuid4

from app.config import DEFAULT_DATA_DIR, resolve_user_data_dir
from app.services.json_mapping_store import JsonMappingStore

DEFAULT_ICON = "default.svg"
CUSTOM_ICON_PREFIX = "custom/"
ALLOWED_ICON_SUFFIXES = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
# SVG remains available for manual mappings; uploads exclude it until sanitized.
UPLOADABLE_ICON_SUFFIXES = ALLOWED_ICON_SUFFIXES - {".svg"}
MAX_CUSTOM_ICON_SIZE = 2 * 1024 * 1024
UPLOADED_ICON_PREFIX = "uploaded-"

logger = logging.getLogger(__name__)


class IconService:
    def __init__(self, data_dir=DEFAULT_DATA_DIR, user_data_dir=None):
        self.data_dir = Path(data_dir)
        self.user_data_dir = resolve_user_data_dir(self.data_dir, user_data_dir)
        self.icons_dir = self.data_dir / "icons"
        self.custom_icons_dir = self.user_data_dir / "icons"
        self.custom_icons_store = JsonMappingStore(
            self.user_data_dir,
            "custom_icons.json",
        )
        self._custom_icon_lock = threading.Lock()
        self.default_icons_path = self.data_dir / "default_icons.json"

    def get_icon(self, image_name, container_name):
        # A container-specific choice takes precedence over its image default.
        try:
            custom_icon = self.get_custom_icon(container_name)
        except FileNotFoundError:
            logger.exception(
                "Configured icon for container %r is unavailable; using the image default.",
                container_name,
            )
            custom_icon = None

        if custom_icon:
            return custom_icon

        # Tags and digests vary between deployments; the repository identifies the app.
        image_name = image_name.split("@", 1)[0]
        if ":" in image_name.rsplit("/", 1)[-1]:
            image_name = image_name.rsplit(":", 1)[0]

        default_icons = self.get_default_icons()
        icon = default_icons.get(image_name, DEFAULT_ICON)
        if not isinstance(icon, str):
            raise TypeError(f"Default icon for image {image_name!r} must be a string")
        icon_path = Path(icon)
        if (
            icon_path.name != icon
            or icon_path.suffix.lower() not in ALLOWED_ICON_SUFFIXES
        ):
            raise ValueError(
                f"Invalid default icon filename for image {image_name!r}: {icon!r}"
            )
        return icon

    def get_default_icons(self):
        # Read on each lookup so edits to the mounted catalog need no restart.
        if not self.default_icons_path.is_file():
            return {}

        with self.default_icons_path.open(encoding="utf-8") as file:
            icons = json.load(file)

        if not isinstance(icons, dict):
            raise TypeError(f"{self.default_icons_path} must contain a JSON object")

        return icons

    def get_custom_icon(self, container_name):
        # An absent config is a valid first-run state; use the built-in default.
        icon_name = self.custom_icons_store.get(container_name)
        if icon_name is None:
            return None

        # Accept only supported filenames, never arbitrary paths from the config.
        icon_path = Path(icon_name)
        if (
            icon_path.name != icon_name
            or icon_path.suffix.lower() not in ALLOWED_ICON_SUFFIXES
        ):
            raise ValueError(f"Invalid custom icon filename: {icon_name!r}")

        if not (self.custom_icons_dir / icon_name).is_file():
            raise FileNotFoundError(
                f"Custom icon file not found: {self.custom_icons_dir / icon_name}"
            )

        return f"{CUSTOM_ICON_PREFIX}{icon_name}"

    def set_custom_icon(self, container_name, filename, content):
        suffix = Path(filename).suffix.lower() if isinstance(filename, str) else ""
        if suffix not in UPLOADABLE_ICON_SUFFIXES:
            raise ValueError("Icon must be a PNG, JPEG, GIF, or WebP file")
        if not isinstance(content, bytes) or not content:
            raise ValueError("Icon file is empty or invalid")
        # The HTTP route also checks size; this protects direct service callers.
        if len(content) > MAX_CUSTOM_ICON_SIZE:
            raise ValueError("Icon must be 2 MiB or smaller")
        if not self._matches_image_signature(suffix, content):
            raise ValueError("Icon contents do not match the file extension")

        with self._custom_icon_lock:
            previous_icon = self.custom_icons_store.get(container_name)
            # Never use the client-supplied filename as a storage path.
            icon_name = f"{UPLOADED_ICON_PREFIX}{uuid4().hex}{suffix}"
            icon_path = self.custom_icons_dir / icon_name
            self.custom_icons_dir.mkdir(parents=True, exist_ok=True)

            try:
                icon_path.write_bytes(content)
                self.custom_icons_store.set(container_name, icon_name)
            except Exception:
                try:
                    icon_path.unlink(missing_ok=True)
                except OSError as cleanup_error:
                    logger.warning(
                        "Could not remove uncommitted custom icon %r: %s",
                        icon_name,
                        cleanup_error,
                    )
                raise

            # Only remove the old file after the new mapping has been persisted.
            self._remove_uploaded_icon_if_unused(previous_icon)

            return f"{CUSTOM_ICON_PREFIX}{icon_name}"

    def clear_custom_icon(self, container_name):
        with self._custom_icon_lock:
            previous_icon = self.custom_icons_store.get(container_name)
            self.custom_icons_store.remove(container_name)
            self._remove_uploaded_icon_if_unused(previous_icon)

    @staticmethod
    def _matches_image_signature(suffix, content):
        # The client controls the filename, so verify that the bytes match its suffix.
        if suffix == ".webp":
            return (
                len(content) >= 12
                and content[:4] == b"RIFF"
                and content[8:12] == b"WEBP"
            )
        if suffix in {".jpg", ".jpeg"}:
            return content.startswith(b"\xff\xd8\xff")

        signatures = {
            ".gif": (b"GIF87a", b"GIF89a"),
            ".png": (b"\x89PNG\r\n\x1a\n",),
        }
        return any(
            content.startswith(signature) for signature in signatures.get(suffix, ())
        )

    def _remove_uploaded_icon_if_unused(self, icon_name):
        if icon_name is None or not icon_name.startswith(UPLOADED_ICON_PREFIX):
            return

        icon_path = Path(icon_name)
        # A file mapped to another container must remain available.
        if (
            icon_path.name != icon_name
            or icon_path.suffix.lower() not in UPLOADABLE_ICON_SUFFIXES
            or icon_name in self.custom_icons_store.get_all().values()
        ):
            return

        try:
            (self.custom_icons_dir / icon_name).unlink(missing_ok=True)
        except OSError as error:
            logger.warning(
                "Could not remove unused custom icon %r: %s", icon_name, error
            )
