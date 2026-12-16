import unittest
from unittest.mock import MagicMock, patch

from components.container_card import _build_container_url, render_container


class TestContainerCard(unittest.TestCase):
    def setUp(self):
        container = {
            "id": "abc123",
            "name": "Jellyfin",
            "status": "running",
            "ports": ["8096/tcp"],
            "published_port": "8096",
            "web_ports": [
                {"container_port": "8096/tcp", "published_port": "8096"}
            ],
            "web_port": "8096/tcp",
            "web_port_source": "automatic",
            "web_path": "/",
            "icon": "jellyfin.svg",
        }
        self.container = container
        self.columns = [MagicMock(), MagicMock()]
        columns_patcher = patch(
            "components.container_card.st.columns",
            side_effect=lambda count: self.columns[:count],
        )
        self.addCleanup(columns_patcher.stop)
        self.state_columns = columns_patcher.start()
        context_patcher = patch("components.container_card.st.context")
        self.addCleanup(context_patcher.stop)
        self.streamlit_context = context_patcher.start()
        self.streamlit_context.url = "http://nas:8501"
        text_input_patcher = patch("components.container_card.st.text_input")
        self.addCleanup(text_input_patcher.stop)
        self.text_input = text_input_patcher.start()
        self.text_input.return_value = "/"
        file_uploader_patcher = patch(
            "components.container_card.st.file_uploader",
            return_value=None,
        )
        self.addCleanup(file_uploader_patcher.stop)
        self.file_uploader = file_uploader_patcher.start()

    def test_state_actions_ShouldOfferOnlySupportedOperations(self):
        from components.container_card import _render_container_state_actions

        for status, labels in (
            ("running", ["Stop", "Restart"]), ("created", ["Start"]), ("exited", ["Start"]),
            ("paused", None), ("restarting", None), ("removing", None), ("dead", None),
        ):
            with self.subTest(status=status), patch(
                "components.container_card.st.button", return_value=False
            ) as button:
                self.state_columns.reset_mock()
                _render_container_state_actions({**self.container, "status": status})
                if labels:
                    self.state_columns.assert_called_once_with(len(labels))
                else:
                    self.state_columns.assert_not_called()
                self.assertEqual(button.call_count, len(labels or []))
                for label in labels or []:
                    button.assert_any_call(label, key=f"{label.lower()}-abc123")

    def test_state_actions_ShouldRefreshOnSuccessAndShowRequestFailures(self):
        import requests
        from components.container_card import _render_container_state_actions

        for status, action, result in (("running", "stop", "stopped"), ("exited", "start", "started"), ("running", "restart", "restarted")):
            for failure in (False, True):
                with (
                    self.subTest(action=action, failure=failure),
                    patch(
                        "components.container_card.st.button",
                        side_effect=lambda label, **kwargs: label.lower() == action,
                    ),
                    patch(f"components.container_card.{action}_container") as operation,
                    patch("components.container_card.st.success") as success,
                    patch("components.container_card.st.error") as error,
                    patch("components.container_card.st.rerun") as rerun,
                ):
                    if failure:
                        operation.side_effect = requests.HTTPError("failed")
                    _render_container_state_actions({**self.container, "status": status})
                    operation.assert_called_once_with("abc123")
                    if failure:
                        error.assert_called_once()
                        success.assert_not_called()
                        rerun.assert_not_called()
                    else:
                        success.assert_called_once_with(f"Jellyfin {result}")
                        rerun.assert_called_once()
                        error.assert_not_called()

    def test_build_container_url_ShouldAppendCustomPath_AndKeepRootDefault(self):
        self.assertEqual(
            _build_container_url("http://nas:8501", "8096", "/admin/"),
            "http://nas:8096/admin/",
        )
        self.assertEqual(
            _build_container_url("http://nas:8501", "8096", "/"),
            "http://nas:8096",
        )

    @patch("components.container_card.st.caption")
    @patch("components.container_card.st.markdown")
    @patch("components.container_card.st.button", return_value=False)
    @patch("components.container_card.st.selectbox", return_value="8096/tcp")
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
        mock_selectbox,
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
        self.assertEqual(mock_button.call_count, 5)
        mock_button.assert_any_call("Save web port", key="save-web-port-abc123")
        mock_button.assert_any_call("Save web path", key="save-web-path-abc123")
        mock_button.assert_any_call("Restart", key="restart-abc123")
        mock_button.assert_any_call("Stop", key="stop-abc123")
        mock_button.assert_any_call(
            "Hide from dashboard",
            key="visibility-abc123",
        )
        mock_selectbox.assert_called_once()
        self.assertIsNone(mock_selectbox.call_args.args[1][0])
        self.assertEqual(mock_selectbox.call_args.kwargs["index"], 0)
        mock_markdown.assert_called_once_with("**Jellyfin**")
        mock_caption.assert_any_call("Ports: 8096/tcp")
        mock_caption.assert_any_call("running")

    def test_render_container_ShouldInitializeWebPortSelection_BySource(self):
        for source, expected_index in (
            ("automatic", 0),
            ("label", 0),
            ("override", 1),
        ):
            with self.subTest(source=source):
                self.container["web_port_source"] = source

                with (
                    patch("components.container_card.st.caption"),
                    patch("components.container_card.st.markdown"),
                    patch("components.container_card.st.button", return_value=False),
                    patch(
                        "components.container_card.st.selectbox",
                        return_value=None,
                    ) as mock_selectbox,
                    patch("components.container_card.st.popover"),
                    patch(
                        "components.container_card.st.columns",
                        return_value=self.columns,
                    ),
                    patch("components.container_card.st.container"),
                    patch("components.container_card.st.image"),
                    patch(
                        "components.container_card.fetch_icon_image",
                        return_value=b"<svg></svg>",
                    ),
                ):
                    render_container(self.container)

                self.assertEqual(
                    mock_selectbox.call_args.kwargs["index"],
                    expected_index,
                )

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
    @patch(
        "components.container_card.st.button",
        side_effect=[False, False, False, False, True],
    )
    @patch("components.container_card.st.selectbox", return_value="8096/tcp")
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
        mock_selectbox,
        mock_button,
        mock_restart_container,
        mock_image,
        mock_success,
        mock_markdown,
        mock_caption,
    ):
        mock_columns.return_value = self.columns

        with patch("components.container_card.st.rerun") as mock_rerun:
            render_container(self.container)

        mock_restart_container.assert_called_once_with("abc123")
        mock_success.assert_called_once_with("Jellyfin restarted")
        mock_rerun.assert_called_once()

    @patch("components.container_card.st.rerun")
    @patch("components.container_card.st.caption")
    @patch("components.container_card.st.markdown")
    @patch("components.container_card.st.success")
    @patch(
        "components.container_card.st.button",
        side_effect=[True, False, False, False, False],
    )
    @patch("components.container_card.st.selectbox", return_value="8096/tcp")
    @patch("components.container_card.set_web_port")
    @patch("components.container_card.st.popover")
    @patch("components.container_card.st.columns")
    @patch("components.container_card.st.container")
    @patch("components.container_card.st.image")
    @patch("components.container_card.fetch_icon_image", return_value=b"<svg></svg>")
    def test_render_container_ShouldSaveSelectedWebPort_WhenSaveIsClicked(
        self,
        mock_fetch_icon,
        mock_image,
        mock_container,
        mock_columns,
        mock_popover,
        mock_set_web_port,
        mock_selectbox,
        mock_button,
        mock_success,
        mock_markdown,
        mock_caption,
        mock_rerun,
    ):
        mock_columns.return_value = self.columns

        render_container(self.container)

        mock_set_web_port.assert_called_once_with("abc123", "8096/tcp")
        mock_success.assert_called_once_with("Web port saved")
        mock_rerun.assert_called_once()

    def test_render_container_ShouldExplainAmbiguousPorts_WhenSeveralArePublished(self):
        self.container["published_port"] = None
        self.container["web_ports"].append(
            {"container_port": "8000/tcp", "published_port": "8000"}
        )
        self.container["web_port"] = None
        self.container["web_port_source"] = "ambiguous"

        with (
            patch("components.container_card.st.caption") as mock_caption,
            patch("components.container_card.st.warning") as mock_warning,
            patch("components.container_card.st.markdown"),
            patch("components.container_card.st.button", return_value=False),
            patch("components.container_card.st.selectbox", return_value=None),
            patch("components.container_card.st.popover"),
            patch("components.container_card.st.columns", return_value=self.columns),
            patch("components.container_card.st.container"),
            patch("components.container_card.st.image"),
            patch(
                "components.container_card.fetch_icon_image",
                return_value=b"<svg></svg>",
            ),
        ):
            render_container(self.container)

        mock_caption.assert_any_call(
            "Multiple published TCP ports; choose the web interface."
        )
        mock_warning.assert_called_once_with(
            "Choose a web port in the actions menu."
        )

    def test_render_container_ShouldSaveCustomPath_WhenSaveIsClicked(self):
        self.text_input.return_value = "/admin/"

        with (
            patch("components.container_card.st.caption"),
            patch("components.container_card.st.markdown"),
            patch(
                "components.container_card.st.button",
                side_effect=[False, True, False, False, False],
            ),
            patch("components.container_card.st.selectbox", return_value=None),
            patch("components.container_card.set_web_path") as mock_set_path,
            patch("components.container_card.st.popover"),
            patch("components.container_card.st.columns", return_value=self.columns),
            patch("components.container_card.st.container"),
            patch("components.container_card.st.image"),
            patch("components.container_card.st.success") as mock_success,
            patch("components.container_card.st.rerun") as mock_rerun,
            patch(
                "components.container_card.fetch_icon_image",
                return_value=b"<svg></svg>",
            ),
        ):
            render_container(self.container)

        mock_set_path.assert_called_once_with("abc123", "/admin/")
        mock_success.assert_called_once_with("Web path saved")
        mock_rerun.assert_called_once()

    def test_render_container_ShouldHideWebPath_WhenNoPublishedWebPortExists(self):
        self.container["published_port"] = None
        self.container["web_ports"] = []

        with (
            patch("components.container_card.st.caption"),
            patch("components.container_card.st.markdown"),
            patch(
                "components.container_card.st.button",
                return_value=False,
            ) as mock_button,
            patch("components.container_card.st.popover"),
            patch("components.container_card.st.columns", return_value=self.columns),
            patch("components.container_card.st.container"),
            patch("components.container_card.st.image"),
            patch(
                "components.container_card.fetch_icon_image",
                return_value=b"<svg></svg>",
            ),
        ):
            render_container(self.container)

        self.text_input.assert_not_called()
        self.assertEqual(mock_button.call_count, 3)
        mock_button.assert_any_call("Hide from dashboard", key="visibility-abc123")
        mock_button.assert_any_call("Restart", key="restart-abc123")
        mock_button.assert_any_call("Stop", key="stop-abc123")

    def test_render_container_ShouldHideOrShowContainer_WhenVisibilityActionIsClicked(
        self,
    ):
        for initially_hidden, expected_hidden, expected_label in (
            (False, True, "Hide from dashboard"),
            (True, False, "Show on dashboard"),
        ):
            with self.subTest(initially_hidden=initially_hidden):
                self.container["hidden"] = initially_hidden
                with (
                    patch("components.container_card.st.caption"),
                    patch("components.container_card.st.markdown"),
                    patch(
                        "components.container_card.st.button",
                        side_effect=[False, False, True, False, False],
                    ) as mock_button,
                    patch("components.container_card.st.selectbox"),
                    patch(
                        "components.container_card.set_container_hidden"
                    ) as mock_set_hidden,
                    patch("components.container_card.st.popover"),
                    patch(
                        "components.container_card.st.columns",
                        return_value=self.columns,
                    ),
                    patch("components.container_card.st.container"),
                    patch("components.container_card.st.image"),
                    patch("components.container_card.st.success") as mock_success,
                    patch("components.container_card.st.rerun") as mock_rerun,
                    patch(
                        "components.container_card.fetch_icon_image",
                        return_value=b"<svg></svg>",
                    ),
                ):
                    render_container(self.container)

                mock_set_hidden.assert_called_once_with(
                    "abc123",
                    expected_hidden,
                )
                mock_button.assert_any_call(
                    expected_label,
                    key="visibility-abc123",
                )
                mock_success.assert_called_once()
                mock_rerun.assert_called_once()

    def test_render_container_ShouldUploadCustomIcon_WhenUploadIsClicked(self):
        uploaded_icon = MagicMock()
        uploaded_icon.name = "icon.png"
        uploaded_icon.getvalue.return_value = b"\x89PNG\r\n\x1a\nicon"
        self.file_uploader.return_value = uploaded_icon

        with (
            patch("components.container_card.st.caption"),
            patch("components.container_card.st.markdown"),
            patch(
                "components.container_card.st.button",
                side_effect=lambda label, **kwargs: (
                    kwargs.get("key") == "upload-icon-abc123"
                ),
            ) as mock_button,
            patch("components.container_card.st.selectbox"),
            patch(
                "components.container_card.upload_container_icon"
            ) as mock_upload,
            patch("components.container_card.st.popover"),
            patch("components.container_card.st.columns", return_value=self.columns),
            patch("components.container_card.st.container"),
            patch("components.container_card.st.image"),
            patch("components.container_card.st.success") as mock_success,
            patch("components.container_card.st.rerun") as mock_rerun,
            patch(
                "components.container_card.fetch_icon_image",
                return_value=b"<svg></svg>",
            ),
        ):
            render_container(self.container)

        mock_upload.assert_called_once_with(
            "abc123",
            "icon.png",
            b"\x89PNG\r\n\x1a\nicon",
        )
        mock_button.assert_any_call("Upload icon", key="upload-icon-abc123")
        self.file_uploader.assert_called_once_with(
            "Custom icon",
            type=["gif", "jpg", "jpeg", "png", "webp"],
            max_upload_size=2,
            key="custom-icon-upload-abc123",
        )
        mock_success.assert_called_once_with("Custom icon saved")
        mock_rerun.assert_called_once()

    def test_render_container_ShouldRestoreDefaultIcon_WhenResetIsClicked(self):
        self.container["icon"] = "custom/uploaded-icon.png"

        with (
            patch("components.container_card.st.caption"),
            patch("components.container_card.st.markdown"),
            patch(
                "components.container_card.st.button",
                side_effect=lambda label, **kwargs: (
                    kwargs.get("key") == "clear-icon-abc123"
                ),
            ) as mock_button,
            patch("components.container_card.st.selectbox"),
            patch(
                "components.container_card.clear_container_icon"
            ) as mock_clear_icon,
            patch("components.container_card.st.popover"),
            patch("components.container_card.st.columns", return_value=self.columns),
            patch("components.container_card.st.container"),
            patch("components.container_card.st.image"),
            patch("components.container_card.st.success") as mock_success,
            patch("components.container_card.st.rerun") as mock_rerun,
            patch(
                "components.container_card.fetch_icon_image",
                return_value=b"<svg></svg>",
            ),
        ):
            render_container(self.container)

        mock_clear_icon.assert_called_once_with("abc123")
        mock_button.assert_any_call("Use default icon", key="clear-icon-abc123")
        mock_success.assert_called_once_with("Default icon restored")
        mock_rerun.assert_called_once()


if __name__ == "__main__":
    unittest.main()
