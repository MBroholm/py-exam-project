import json
import logging
from pathlib import Path

# Resolve data beside the backend package so behavior does not depend on cwd.
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DEFAULT_ICON = "📦"
FILE_ICON_PREFIX = "file:"
ALLOWED_ICON_SUFFIXES = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}

IMAGE_ICONS = {
    "grafana/grafana": "📊",
    "jellyfin/jellyfin": "file:jellyfin.svg",
    "portainer/portainer-ce": "🐳",
    "prom/prometheus": "📈",
    "homeassistant/home-assistant": "🏠",
    "nginx": "file:nginx.svg",
}

logger = logging.getLogger(__name__)


class IconService:
    def __init__(self, data_dir=DEFAULT_DATA_DIR):
        self.data_dir = Path(data_dir)
        self.icons_dir = self.data_dir / "icons"
        self.config_path = self.data_dir / "icons.json"

    def get_icon(self, image_name, container_name):
        # A container-specific choice takes precedence over its image default.
        try:
            custom_icon = self.get_custom_icon(container_name)
        except FileNotFoundError as error:
            logger.error(
                "Configured icon for container %r is unavailable: %s; using the image default.",
                container_name,
                error,
            )
            custom_icon = None

        if custom_icon:
            return f"{FILE_ICON_PREFIX}{custom_icon}"

        # Tags and digests vary between deployments; the repository identifies the app.
        image_name = image_name.split("@", 1)[0]
        if ":" in image_name.rsplit("/", 1)[-1]:
            image_name = image_name.rsplit(":", 1)[0]

        return IMAGE_ICONS.get(image_name, DEFAULT_ICON)

    def get_custom_icon(self, container_name):
        # An absent config is a valid first-run state; use the built-in default.
        if not self.config_path.is_file():
            return None

        with self.config_path.open(encoding="utf-8") as file:
            icons = json.load(file)

        if not isinstance(icons, dict):
            raise ValueError(f"{self.config_path} must contain a JSON object")

        icon_name = icons.get(container_name)
        if icon_name is None:
            return None
        if not isinstance(icon_name, str):
            raise ValueError(f"Custom icon for {container_name!r} must be a filename")

        # Accept only supported filenames, never arbitrary paths from the config.
        icon_path = Path(icon_name)
        if (
            icon_path.name != icon_name
            or icon_path.suffix.lower() not in ALLOWED_ICON_SUFFIXES
        ):
            raise ValueError(f"Invalid custom icon filename: {icon_name!r}")

        if not (self.icons_dir / icon_name).is_file():
            raise FileNotFoundError(
                f"Custom icon file not found: {self.icons_dir / icon_name}"
            )

        return icon_name
