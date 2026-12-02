class Container:
    def __init__(self, id, name, status, ports, url, image, icon):
        self.id = id
        self.name = name
        self.status = status
        self.ports = ports
        self.url = url
        self.image = image
        self.icon = icon

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "ports": self.ports,
            "url": self.url,
            "image": self.image,
            "icon": self.icon,
        }
