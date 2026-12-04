class Container:
    """Container summary shared by the Docker service and API."""

    def __init__(self, id, name, status, ports, published_port, image, icon):
        self.id = id
        self.name = name
        self.status = status
        self.ports = ports
        self.published_port = published_port
        self.image = image
        self.icon = icon

    def to_dict(self):
        # Keep the API payload explicit instead of exposing object internals.
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "ports": self.ports,
            "published_port": self.published_port,
            "image": self.image,
            "icon": self.icon,
        }
