import os
from urllib.parse import quote

import requests

# Compose uses service DNS here; local development falls back to loopback.
BASE_URL = os.environ.get("API_URL", "http://127.0.0.1:5000").rstrip("/")

def get_containers():

    response = requests.get(
        f"{BASE_URL}/containers"
    )

    response.raise_for_status()

    return response.json()


def fetch_icon_image(icon):
    icon_name = icon.removeprefix("file:")
    # Keep the filename within one URL segment when requesting it from the API.
    response = requests.get(f"{BASE_URL}/icons/{quote(icon_name, safe='')}")
    response.raise_for_status()
    if response.headers.get("Content-Type", "").startswith("image/svg+xml"):
        return response.text
    return response.content


def restart_container(container_id):

    response = requests.post(
        f"{BASE_URL}/containers/{container_id}/restart"
    )

    response.raise_for_status()

    return response.json()