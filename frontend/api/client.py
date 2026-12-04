import logging
import os
from urllib.parse import quote

import requests

# Compose uses service DNS here; local development falls back to loopback.
BASE_URL = os.environ.get("API_URL", "http://127.0.0.1:5000").rstrip("/")
REQUEST_TIMEOUT = (3.05, 10)
logger = logging.getLogger(__name__)

def get_containers():

    response = requests.get(
        f"{BASE_URL}/containers"
    )

    response.raise_for_status()

    return response.json()


def fetch_icon_image(icon):
    icon_path = icon
    # Preserve the custom/default namespace while escaping the filename.
    try:
        response = requests.get(
            f"{BASE_URL}/icons/{quote(icon_path, safe='/')}",
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        logger.warning("Could not load container icon %r: %s", icon_path, error)
        return None

    if response.headers.get("Content-Type", "").startswith("image/svg+xml"):
        return response.text
    return response.content


def restart_container(container_id):

    response = requests.post(
        f"{BASE_URL}/containers/{container_id}/restart"
    )

    response.raise_for_status()

    return response.json()


def set_web_port(container_id, container_port):
    response = requests.put(
        f"{BASE_URL}/containers/{container_id}/web-port",
        json={"port": container_port},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()


def set_web_path(container_id, path):
    response = requests.put(
        f"{BASE_URL}/containers/{container_id}/web-path",
        json={"path": path},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()