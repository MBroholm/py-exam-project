import logging
import os
from urllib.parse import quote

import requests

# Compose uses service DNS here; local development falls back to loopback.
BASE_URL = os.environ.get("API_URL", "http://127.0.0.1:5000").rstrip("/")
REQUEST_TIMEOUT = (3.05, 10)
CONTAINER_ACTION_TIMEOUT = (3.05, 65)
logger = logging.getLogger(__name__)
http_client = requests.Session()


def get_containers():
    response = http_client.request(
        "GET",
        f"{BASE_URL}/containers",
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    return response.json()


def get_admin_auth_status():
    response = http_client.request(
        "GET",
        f"{BASE_URL}/auth/status",
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()


def setup_admin_password(setup_token, password):
    response = http_client.request(
        "POST",
        f"{BASE_URL}/auth/setup",
        json={"setup_token": setup_token, "password": password},
        timeout=REQUEST_TIMEOUT,
    )
    if response.status_code in {400, 403, 409}:
        return response.json()
    response.raise_for_status()

    return response.json()


def verify_admin_password(password):
    response = http_client.request(
        "POST",
        f"{BASE_URL}/auth/login",
        json={"password": password},
        timeout=REQUEST_TIMEOUT,
    )
    if response.status_code == 401:
        return False
    if response.status_code == 429:
        retry_after = response.headers.get("Retry-After", "60")
        raise requests.HTTPError(
            f"Too many login attempts. Try again in {retry_after} seconds.",
            response=response,
        )
    response.raise_for_status()

    return response.json()["authenticated"]


def fetch_icon_image(icon):
    icon_path = icon
    # Preserve the custom/default namespace while escaping the filename.
    try:
        response = http_client.request(
            "GET",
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


def upload_container_icon(container_id, filename, content):
    response = http_client.request(
        "PUT",
        f"{BASE_URL}/containers/{container_id}/icon",
        files={"icon": (filename, content)},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()


def clear_container_icon(container_id):
    response = http_client.request(
        "DELETE",
        f"{BASE_URL}/containers/{container_id}/icon",
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()


def start_container(container_id):
    response = http_client.request(
        "POST",
        f"{BASE_URL}/containers/{container_id}/start",
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()


def stop_container(container_id):
    response = http_client.request(
        "POST",
        f"{BASE_URL}/containers/{container_id}/stop",
        timeout=CONTAINER_ACTION_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()


def restart_container(container_id):
    response = http_client.request(
        "POST",
        f"{BASE_URL}/containers/{container_id}/restart",
        timeout=CONTAINER_ACTION_TIMEOUT,
    )

    response.raise_for_status()

    return response.json()


def set_web_port(container_id, container_port):
    response = http_client.request(
        "PUT",
        f"{BASE_URL}/containers/{container_id}/web-port",
        json={"port": container_port},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()


def set_web_path(container_id, path):
    response = http_client.request(
        "PUT",
        f"{BASE_URL}/containers/{container_id}/web-path",
        json={"path": path},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()


def set_container_hidden(container_id, hidden):
    response = http_client.request(
        "PUT",
        f"{BASE_URL}/containers/{container_id}/hidden",
        json={"hidden": hidden},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()

    return response.json()
