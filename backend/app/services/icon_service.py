import json

DEFAULT_ICON = "default.png"

IMAGE_ICONS = {
    "grafana/grafana": "grafana.png",
    "jellyfin/jellyfin": "jellyfin.png",
    "portainer/portainer-ce": "portainer.png",
    "prom/prometheus": "prometheus.png",
    "homeassistant/home-assistant": "homeassistant.png",
}


class IconService:
    def get_icon(self, image_name, container_name):

        custom_icon = self.get_custom_icon(container_name)

        if custom_icon:
            return custom_icon

        return IMAGE_ICONS.get(image_name, DEFAULT_ICON)

    def get_custom_icon(self, container_name):

        with open("data/icons.json") as file:
            icons = json.load(file)

        return icons.get(container_name)
