from app.services.json_mapping_store import JsonMappingStore


class ContainerVisibilityService:
    def __init__(self, user_data_dir):
        self.store = JsonMappingStore(user_data_dir, "hidden_containers.json")
        self.user_data_dir = self.store.user_data_dir

    def is_hidden(self, container_name):
        return self.store.get(container_name) == "true"

    def set_hidden(self, container_name, hidden):
        if hidden:
            self.store.set(container_name, "true")
        else:
            self.store.remove(container_name)
