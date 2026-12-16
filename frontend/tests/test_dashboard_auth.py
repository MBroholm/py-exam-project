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


if __name__ == "__main__":
    unittest.main()
