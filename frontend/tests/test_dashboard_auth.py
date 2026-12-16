import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

DASHBOARD_PATH = Path(__file__).resolve().parents[1] / "main.py"


class TestDashboardAuthentication(unittest.TestCase):
    @patch(
        "components.authentication.get_admin_auth_status",
        return_value={"configured": True},
    )
    @patch("api.client.get_containers")
    def test_dashboard_ShouldRequireLogin_BeforeLoadingContainers(
        self,
        mock_get_containers,
        mock_get_auth_status,
    ):
        app = AppTest.from_file(str(DASHBOARD_PATH)).run()

        self.assertFalse(app.exception)
        self.assertEqual([field.label for field in app.text_input], ["Password"])
        mock_get_auth_status.assert_called_once_with()
        mock_get_containers.assert_not_called()

    @patch(
        "components.authentication.get_admin_auth_status",
        return_value={"configured": True},
    )
    @patch("components.authentication.verify_admin_password", return_value=True)
    @patch("api.client.get_containers", return_value=[])
    def test_dashboard_ShouldLoadContainers_AfterSuccessfulLogin(
        self,
        mock_get_containers,
        mock_verify_password,
        mock_get_auth_status,
    ):
        app = AppTest.from_file(str(DASHBOARD_PATH)).run()
        app.text_input[0].set_value("correct-password")
        app.button[0].click().run()

        self.assertFalse(app.exception)
        mock_get_auth_status.assert_called()
        mock_verify_password.assert_called_once_with("correct-password")
        mock_get_containers.assert_called_once_with()
        self.assertEqual(
            app.info[0].value,
            "No containers found. Start a container on this Docker host to see it here.",
        )

    @patch(
        "components.authentication.get_admin_auth_status",
        return_value={"configured": True},
    )
    @patch("components.container_card.render_container")
    @patch("api.client.get_containers")
    def test_dashboard_ShouldDistinguishSearchMisses_FromHiddenContainers(
        self, mock_get_containers, mock_render_container, mock_get_auth_status
    ):
        container = {"name": "nginx", "status": "running", "hidden": True}
        mock_get_containers.return_value = [container]
        app = AppTest.from_file(str(DASHBOARD_PATH))
        app.session_state["dashboard_authenticated"] = True
        app.run()

        self.assertFalse(app.exception)
        self.assertFalse(app.info)
        self.assertEqual(app.expander[0].label, "Hidden (1)")
        mock_render_container.assert_called_once_with(container)

        app.text_input[0].set_value("missing").run()

        self.assertFalse(app.exception)
        self.assertEqual(app.info[0].value, "No containers match your search.")
        self.assertFalse(app.expander)

        app.text_input[0].set_value("").run()
        self.assertFalse(app.exception)
        self.assertFalse(app.info)
        self.assertEqual(app.expander[0].label, "Hidden (1)")


if __name__ == "__main__":
    unittest.main()
