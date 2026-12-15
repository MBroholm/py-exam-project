import json
import os
import tempfile
import threading
from pathlib import Path


class JsonMappingStore:
    def __init__(self, user_data_dir, filename):
        self.user_data_dir = Path(user_data_dir)
        self.config_path = self.user_data_dir / filename
        self._lock = threading.Lock()

    def get(self, key, default=None):
        with self._lock:
            return self._load().get(key, default)

    def get_all(self):
        """Return a validated snapshot of the mapping."""
        with self._lock:
            return self._load()

    def set(self, key, value):
        with self._lock:
            mapping = self._load()
            mapping[key] = value
            self._write(mapping)

    def remove(self, key):
        with self._lock:
            mapping = self._load()
            mapping.pop(key, None)
            self._write(mapping)

    def _load(self):
        if not self.config_path.is_file():
            return {}

        with self.config_path.open(encoding="utf-8") as file:
            mapping = json.load(file)

        if not isinstance(mapping, dict):
            raise TypeError(f"{self.config_path} must contain a JSON object")
        if any(
            not isinstance(key, str) or not isinstance(value, str)
            for key, value in mapping.items()
        ):
            raise TypeError(
                f"{self.config_path} must map container names to string values"
            )

        return mapping

    def _write(self, mapping):
        self.user_data_dir.mkdir(parents=True, exist_ok=True)
        file_descriptor, temporary_path = tempfile.mkstemp(
            dir=self.user_data_dir,
            prefix=f".{self.config_path.stem}.",
            suffix=".tmp",
        )
        try:
            with os.fdopen(file_descriptor, "w", encoding="utf-8") as file:
                json.dump(mapping, file, indent=2, sort_keys=True)
                file.write("\n")
            os.replace(temporary_path, self.config_path)
        finally:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)
