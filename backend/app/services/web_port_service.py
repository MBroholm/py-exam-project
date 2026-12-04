from app.services.json_mapping_store import JsonMappingStore


class WebPortService:
    def __init__(self, user_data_dir):
        self.store = JsonMappingStore(user_data_dir, "web_ports.json")
        self.user_data_dir = self.store.user_data_dir

    def get_port(self, container_name):
        return self.store.get(container_name)

    def set_port(self, container_name, container_port):
        if container_port is None:
            self.store.remove(container_name)
        else:
            self.store.set(container_name, container_port)
