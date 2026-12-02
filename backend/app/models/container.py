class Container:
    """Container summary shared by the Docker service and API."""

    def __init__(self, id, name, status, ports, url, image, icon):
        self.id = id
        self.name = name
        self.status = status
        self.ports = ports
        self.url = url
        self.image = image
        self.icon = icon

    def to_dict(self):
        # Keep the API payload explicit instead of exposing object internals.
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "ports": self.ports,
            "url": self.url,
            "image": self.image,
            "icon": self.icon,
        }
