import unittest
from unittest.mock import MagicMock, patch

from components.container_card import render_container


class TestContainerCard(unittest.TestCase):
    def setUp(self):
        container = {
            "id": "abc123",
            "name": "Jellyfin",
            "status": "running",
            "ports": ["8096/tcp"],
            "published_port": "8096",
            "icon": "jellyfin.svg",
        }
        self.container = container
        self.columns = [MagicMock(), MagicMock()]
        context_patcher = patch("components.container_card.st.context")
        self.addCleanup(context_patcher.stop)
        self.streamlit_context = context_patcher.start()
        self.streamlit_context.url = "http://nas:8501"

    @patch("components.container_card.st.caption")
    @patch("components.container_card.st.markdown")
    @patch("components.container_card.st.button", return_value=False)
    @patch("components.container_card.st.popover")
    @patch("components.container_card.st.columns")
    @patch("components.container_card.st.container")
    @patch("components.container_card.st.image")
    @patch("components.container_card.fetch_icon_image", return_value=b"<svg></svg>")
    def test_render_container_ShouldLinkImageAndShowActionMenu_WhenIconLoads(
        self,
        mock_fetch_icon,
        mock_image,
        mock_container,
        mock_columns,
        mock_popover,
        mock_button,
        mock_markdown,
        mock_caption,
    ):
        mock_columns.return_value = self.columns

        render_container(self.container)

        mock_fetch_icon.assert_called_once_with("jellyfin.svg")
        mock_image.assert_called_once_with(
            b"<svg></svg>",
            width=64,
            link="http://nas:8096",
            alt="Jellyfin icon",
        )
        mock_popover.assert_called_once_with(
            "⋮",
            type="tertiary",
            help="Actions for Jellyfin",
            key="actions-abc123",
        )
        mock_button.assert_called_once_with("Restart", key="restart-abc123")
        mock_markdown.assert_called_once_with("**Jellyfin**")
        mock_caption.assert_any_call("Ports: 8096/tcp")
        mock_caption.assert_any_call("running")

    @patch("components.container_card.st.warning")
    @patch("components.container_card.st.caption")
    @patch("components.container_card.st.markdown")
    @patch("components.container_card.st.image")
    @patch("components.container_card.st.button", return_value=False)
    @patch("components.container_card.st.popover")
    @patch("components.container_card.st.columns")
    @patch("components.container_card.st.container")
    @patch("components.container_card.fetch_icon_image", return_value=None)
    def test_render_container_ShouldShowDefaultFile_WhenConfiguredIconCannotLoad(
        self,
        mock_fetch_icon,
        mock_container,
        mock_columns,
        mock_popover,
        mock_button,
        mock_image,
        mock_markdown,
        mock_caption,
        mock_warning,
    ):
        mock_fetch_icon.side_effect = [None, b"<svg>default</svg>"]
        mock_columns.return_value = self.columns

        render_container(self.container)

        mock_warning.assert_called_once()
        mock_fetch_icon.assert_any_call("default.svg")
        mock_image.assert_called_once_with(
            b"<svg>default</svg>",
            width=64,
            link="http://nas:8096",
            alt="Jellyfin icon",
        )

    @patch("components.container_card.st.caption")
    @patch("components.container_card.st.markdown")
    @patch("components.container_card.st.success")
    @patch("components.container_card.st.image")
    @patch("components.container_card.restart_container")
    @patch("components.container_card.st.button", return_value=True)
    @patch("components.container_card.st.popover")
    @patch("components.container_card.st.columns")
    @patch("components.container_card.st.container")
    @patch("components.container_card.fetch_icon_image", return_value=b"<svg></svg>")
    def test_render_container_ShouldRestartContainer_WhenRestartSelected(
        self,
        mock_fetch_icon,
        mock_container,
        mock_columns,
        mock_popover,
        mock_button,
        mock_restart_container,
        mock_image,
        mock_success,
        mock_markdown,
        mock_caption,
    ):
        mock_columns.return_value = self.columns

        render_container(self.container)

        mock_restart_container.assert_called_once_with("abc123")
        mock_success.assert_called_once_with("Jellyfin restarted")


if __name__ == "__main__":
    unittest.main()
