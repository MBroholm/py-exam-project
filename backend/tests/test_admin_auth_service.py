import json
import os
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from app.config import LOCAL_USER_DATA_DIR
from app.services.admin_auth_service import (
    ADMIN_PASSWORD_HASH_KEY,
    MAX_LOGIN_ATTEMPTS,
    SETUP_TOKEN_HASH_KEY,
    AdminAlreadyConfiguredError,
    AdminAuthService,
    InvalidSetupTokenError,
)


class TestAdminAuthService(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.service = AdminAuthService(Path(self.temp_dir.name))
        AdminAuthService._login_attempt_timestamps = []

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_init_ShouldUsePersistentUserDataDirectory_WhenEnvironmentIsMissing(self):
        with patch.dict(os.environ, {}, clear=True):
            service = AdminAuthService()

        self.assertEqual(service.user_data_dir, LOCAL_USER_DATA_DIR)

    def _get_setup_token(self):
        with self.assertLogs("app.services.admin_auth_service", level="WARNING") as logs:
            self.service.initialize_setup()
            self.assertFalse(self.service.get_setup_status())

        return logs.output[0].split("One-time setup token: ", 1)[1]

    def test_initialize_setup_ShouldCreateTokenOnlyOnce_WhenNotConfigured(self):
        setup_token = self._get_setup_token()
        auth_data = json.loads(self.service.store.config_path.read_text())

        self.assertNotEqual(auth_data[SETUP_TOKEN_HASH_KEY], setup_token)
        with self.assertNoLogs("app.services.admin_auth_service", level="WARNING"):
            self.service.initialize_setup()
        self.assertFalse(self.service.get_setup_status())

    def test_set_password_ShouldStoreHashAndConsumeToken_WhenTokenIsValid(self):
        setup_token = self._get_setup_token()
        password = "a-long-admin-passphrase"

        self.service.set_password(setup_token, password)

        auth_data = json.loads(self.service.store.config_path.read_text())
        self.assertIn(ADMIN_PASSWORD_HASH_KEY, auth_data)
        self.assertNotIn(SETUP_TOKEN_HASH_KEY, auth_data)
        self.assertTrue(auth_data[ADMIN_PASSWORD_HASH_KEY].startswith("$argon2id$"))
        self.assertNotIn(password, json.dumps(auth_data))
        self.assertTrue(self.service.verify_password(password))
        self.assertFalse(self.service.verify_password("incorrect-password"))
        self.assertTrue(self.service.get_setup_status())

    def test_set_password_ShouldRejectWrongToken_WhenSetupIsPending(self):
        self._get_setup_token()

        with self.assertRaises(InvalidSetupTokenError):
            self.service.set_password("wrong-token", "a-long-admin-passphrase")

    def test_set_password_ShouldRejectShortPassword_WithoutConsumingToken(self):
        setup_token = self._get_setup_token()

        with self.assertRaisesRegex(ValueError, "between"):
            self.service.set_password(setup_token, "too-short")

        auth_data = json.loads(self.service.store.config_path.read_text())
        self.assertIn(SETUP_TOKEN_HASH_KEY, auth_data)
        self.assertNotIn(ADMIN_PASSWORD_HASH_KEY, auth_data)

    def test_set_password_ShouldRejectSecondSetup_WhenPasswordAlreadyExists(self):
        setup_token = self._get_setup_token()
        self.service.set_password(setup_token, "a-long-admin-passphrase")

        with self.assertRaises(AdminAlreadyConfiguredError):
            self.service.set_password(setup_token, "another-long-passphrase")

    def test_set_password_ShouldAllowOnlyOneInstance_WhenSetupIsConcurrent(self):
        setup_token = self._get_setup_token()
        second_service = AdminAuthService(Path(self.temp_dir.name))
        start_together = threading.Barrier(3)

        def set_password(service, password):
            start_together.wait()
            try:
                service.set_password(setup_token, password)
            except AdminAlreadyConfiguredError:
                return False
            return True

        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(
                set_password,
                self.service,
                "first-admin-passphrase",
            )
            second = executor.submit(
                set_password,
                second_service,
                "second-admin-passphrase",
            )
            start_together.wait()
            successful_setups = [first.result(), second.result()]

        self.assertEqual(successful_setups.count(True), 1)

    def test_allow_login_attempt_ShouldRejectAttempts_WhenWindowIsFull(self):
        for _ in range(MAX_LOGIN_ATTEMPTS):
            self.assertEqual(self.service.allow_login_attempt(), (True, 0))

        allowed, retry_after = self.service.allow_login_attempt()

        self.assertFalse(allowed)
        self.assertGreater(retry_after, 0)
        self.assertLessEqual(retry_after, 60)

    def test_allow_login_attempt_ShouldAllowAttempts_AfterWindowExpires(self):
        timestamps = [1000.0] * (MAX_LOGIN_ATTEMPTS + 1) + [1060.0]
        with patch(
            "app.services.admin_auth_service.time.time",
            side_effect=timestamps,
        ):
            for _ in range(MAX_LOGIN_ATTEMPTS):
                self.assertTrue(self.service.allow_login_attempt()[0])

            self.assertFalse(self.service.allow_login_attempt()[0])
            self.assertTrue(self.service.allow_login_attempt()[0])

    def test_allow_login_attempt_ShouldShareWindow_AcrossServiceInstances(self):
        second_service = AdminAuthService(Path(self.temp_dir.name))
        for _ in range(MAX_LOGIN_ATTEMPTS):
            self.assertTrue(self.service.allow_login_attempt()[0])

        allowed, retry_after = second_service.allow_login_attempt()

        self.assertFalse(allowed)
        self.assertGreater(retry_after, 0)


if __name__ == "__main__":
    unittest.main()
