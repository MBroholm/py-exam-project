import json
import os
import tempfile
import threading
from pathlib import Path


class WebPortService:
    def __init__(self, user_data_dir):
        self.user_data_dir = Path(user_data_dir)
        self.config_path = self.user_data_dir / "web_ports.json"
        self._lock = threading.Lock()

    def get_port(self, container_name):
        with self._lock:
            return self._load().get(container_name)

    def set_port(self, container_name, container_port):
        with self._lock:
            ports = self._load()
            if container_port is None:
                ports.pop(container_name, None)
            else:
                ports[container_name] = container_port
            self._write(ports)

    def _load(self):
        if not self.config_path.is_file():
            return {}

        with self.config_path.open(encoding="utf-8") as file:
            ports = json.load(file)

        if not isinstance(ports, dict):
            raise TypeError(f"{self.config_path} must contain a JSON object")
        if any(
            not isinstance(name, str) or not isinstance(port, str)
            for name, port in ports.items()
        ):
            raise TypeError(f"{self.config_path} must map container names to ports")

        return ports

    def _write(self, ports):
        self.user_data_dir.mkdir(parents=True, exist_ok=True)
        file_descriptor, temporary_path = tempfile.mkstemp(
            dir=self.user_data_dir,
            prefix=".web_ports.",
            suffix=".tmp",
        )
        try:
            with os.fdopen(file_descriptor, "w", encoding="utf-8") as file:
                json.dump(ports, file, indent=2, sort_keys=True)
                file.write("\n")
            os.replace(temporary_path, self.config_path)
        finally:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)
