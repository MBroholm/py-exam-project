import json
import logging
import os
from pathlib import Path

# Resolve data beside the backend package so behavior does not depend on cwd.
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DEFAULT_ICON = "default.svg"
CUSTOM_ICON_PREFIX = "custom/"
ALLOWED_ICON_SUFFIXES = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}

logger = logging.getLogger(__name__)


class IconService:
    def __init__(self, data_dir=DEFAULT_DATA_DIR, user_data_dir=None):
        self.data_dir = Path(data_dir)
        if user_data_dir is None:
            user_data_dir = os.environ.get(
                "USER_DATA_DIR",
                str(self.data_dir),
            )
        self.user_data_dir = Path(user_data_dir).resolve()
        self.icons_dir = self.data_dir / "icons"
        self.custom_icons_dir = self.user_data_dir / "icons"
        self.custom_icons_path = self.user_data_dir / "custom_icons.json"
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
        if not self.custom_icons_path.is_file():
            return None

        with self.custom_icons_path.open(encoding="utf-8") as file:
            icons = json.load(file)

        if not isinstance(icons, dict):
            raise TypeError(f"{self.custom_icons_path} must contain a JSON object")

        icon_name = icons.get(container_name)
        if icon_name is None:
            return None
        if not isinstance(icon_name, str):
            raise TypeError(f"Custom icon for {container_name!r} must be a filename")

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
