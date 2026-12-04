from urllib.parse import unquote, urlsplit

from app.services.json_mapping_store import JsonMappingStore


class WebPathService:
    def __init__(self, user_data_dir):
        self.store = JsonMappingStore(user_data_dir, "web_paths.json")
        self.user_data_dir = self.store.user_data_dir

    def get_path(self, container_name):
        path = self.store.get(container_name, "/")
        return validate_web_path(path)

    def set_path(self, container_name, path):
        path = validate_web_path(path)
        self.store.set(container_name, path)
        return path


def validate_web_path(path):
    if not isinstance(path, str):
        raise ValueError("Web path must be a string")
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("Web path must start with a single slash")
    if "?" in path or "#" in path or "\\" in path:
        raise ValueError("Web path cannot contain a query, fragment, or backslash")
    if any(ord(character) <= 0x20 or ord(character) == 0x7F for character in path):
        raise ValueError("Web path cannot contain whitespace or control characters")

    parsed_path = urlsplit(path)
    if parsed_path.scheme or parsed_path.netloc:
        raise ValueError("Web path must be local to the container host")

    decoded_path = unquote(parsed_path.path)
    if (
        decoded_path.startswith("//")
        or "\\" in decoded_path
        or any(segment in {".", ".."} for segment in decoded_path.split("/"))
    ):
        raise ValueError("Web path cannot contain traversal or escaped separators")

    return path
