import os
from pathlib import Path

# Resolve bundled data relative to the backend package, not the working directory.
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data"
LOCAL_USER_DATA_DIR = Path(__file__).resolve().parents[2] / ".user-data"


def resolve_user_data_dir(default_data_dir=DEFAULT_DATA_DIR, user_data_dir=None):
    if user_data_dir is None:
        user_data_dir = os.environ.get("USER_DATA_DIR", str(default_data_dir))
    return Path(user_data_dir).resolve()
