class Container:
    def __init__(self, id, name, status, ports, url):
        self.id = id
        self.name = name
        self.status = status
        self.ports = ports
        self.url = url

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "ports": self.ports,
            "url": self.url,
        }
