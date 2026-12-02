import unittest
from unittest.mock import MagicMock, patch

from components.container_card import render_container


class TestContainerCard(unittest.TestCase):
    @patch("components.container_card.fetch_icon_image", return_value=None)
    @patch("components.container_card.st.warning")
    @patch("components.container_card.st.subheader")
    @patch("components.container_card.st.write")
    @patch("components.container_card.st.button", return_value=False)
    @patch("components.container_card.st.container", return_value=MagicMock())
    def test_render_container_ShouldShowDefaultAndControls_WhenIconCannotLoad(
        self,
        mock_container,
        mock_button,
        mock_write,
        mock_subheader,
        mock_warning,
        mock_fetch_icon,
    ):
        container = {
            "id": "abc123",
            "name": "Jellyfin",
            "status": "running",
            "ports": ["8096/tcp"],
            "url": None,
            "icon": "file:jellyfin.svg",
        }

        render_container(container)

        mock_fetch_icon.assert_called_once_with("file:jellyfin.svg")
        mock_warning.assert_called_once()
        mock_subheader.assert_called_once_with("📦 Jellyfin")
        mock_write.assert_any_call("Status: running")
        mock_button.assert_called_once_with("Restart", key="restart-abc123")


if __name__ == "__main__":
    unittest.main()
