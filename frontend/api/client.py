import os

import requests

BASE_URL = os.environ.get("API_URL", "http://127.0.0.1:5000").rstrip("/")

def get_containers():

    response = requests.get(
        f"{BASE_URL}/containers"
    )

    response.raise_for_status()

    return response.json()


def restart_container(container_id):

    response = requests.post(
        f"{BASE_URL}/containers/{container_id}/restart"
    )

    response.raise_for_status()

    return response.json()