import tempfile
import unittest

from app.services.container_visibility_service import ContainerVisibilityService


class TestContainerVisibilityService(unittest.TestCase):
    def test_set_hidden_ShouldPersistAndClearVisibility_WhenChanged(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            service = ContainerVisibilityService(temp_dir)

            self.assertFalse(service.is_hidden("nginx"))

            service.set_hidden("nginx", True)
            self.assertTrue(service.is_hidden("nginx"))

            service.set_hidden("nginx", False)
            self.assertFalse(service.is_hidden("nginx"))


if __name__ == "__main__":
    unittest.main()
