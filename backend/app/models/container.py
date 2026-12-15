class Container:
    """Container summary shared by the Docker service and API."""

    def __init__(
        self,
        id,
        name,
        status,
        ports,
        published_port,
        web_ports,
        web_port,
        web_port_source,
        web_path,
        image,
        icon,
        hidden,
    ):
        self.id = id
        self.name = name
        self.status = status
        self.ports = ports
        self.published_port = published_port
        self.web_ports = web_ports
        self.web_port = web_port
        self.web_port_source = web_port_source
        self.web_path = web_path
        self.image = image
        self.icon = icon
        self.hidden = hidden

    def to_dict(self):
        # Keep the API payload explicit instead of exposing object internals.
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "ports": self.ports,
            "published_port": self.published_port,
            "web_ports": self.web_ports,
            "web_port": self.web_port,
            "web_port_source": self.web_port_source,
            "web_path": self.web_path,
            "image": self.image,
            "icon": self.icon,
            "hidden": self.hidden,
        }
