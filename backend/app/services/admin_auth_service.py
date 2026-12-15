import hashlib
import hmac
import logging
import math
import os
import secrets
import threading
import time
from pathlib import Path

from app.config import LOCAL_USER_DATA_DIR
from app.services.json_mapping_store import JsonMappingStore
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ADMIN_PASSWORD_HASH_KEY = "admin_password_hash"
SETUP_TOKEN_HASH_KEY = "setup_token_hash"
# Permit long passphrases while bounding the work required for password checks.
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 1024
MAX_LOGIN_ATTEMPTS = 5
LOGIN_ATTEMPT_WINDOW_SECONDS = 60

logger = logging.getLogger(__name__)


class AdminAlreadyConfiguredError(Exception):
    pass


class InvalidSetupTokenError(Exception):
    pass


class AdminAuthService:
    _setup_lock = threading.Lock()
    _login_attempt_lock = threading.Lock()
    _login_attempt_timestamps = []

    def __init__(self, user_data_dir=None):
        if user_data_dir is None:
            user_data_dir = os.environ.get(
                "USER_DATA_DIR",
                str(LOCAL_USER_DATA_DIR),
            )
        self.user_data_dir = Path(user_data_dir).resolve()
        self.store = JsonMappingStore(self.user_data_dir, "admin_auth.json")
        # PasswordHasher stores the Argon2id parameters and random salt with each hash.
        self.password_hasher = PasswordHasher()

    def get_setup_status(self):
        # Status reads must not create or rotate setup credentials.
        return bool(self.store.get(ADMIN_PASSWORD_HASH_KEY))

    def initialize_setup(self):
        # Generate setup credentials once at API startup, not when a browser loads.
        with self._setup_lock:
            auth_data = self.store.get_all()
            if auth_data.get(ADMIN_PASSWORD_HASH_KEY):
                return
            if auth_data.get(SETUP_TOKEN_HASH_KEY):
                return

            setup_token = secrets.token_urlsafe(32)
            # The raw token is only shown in logs for initial setup.
            self.store.set(
                SETUP_TOKEN_HASH_KEY,
                self._hash_setup_token(setup_token),
            )
            logger.warning(
                "Dashboard admin setup is required. One-time setup token: %s",
                setup_token,
            )

    def set_password(self, setup_token, password):
        self._validate_password(password)

        with self._setup_lock:
            auth_data = self.store.get_all()
            if auth_data.get(ADMIN_PASSWORD_HASH_KEY):
                raise AdminAlreadyConfiguredError

            stored_token_hash = auth_data.get(SETUP_TOKEN_HASH_KEY)
            supplied_token_hash = self._hash_setup_token(setup_token)
            # Compare digests without leaking how much of the token matched.
            if not stored_token_hash or not hmac.compare_digest(
                supplied_token_hash,
                stored_token_hash,
            ):
                raise InvalidSetupTokenError

            self.store.set(
                ADMIN_PASSWORD_HASH_KEY,
                self.password_hasher.hash(password),
            )
            # Saving the password first also closes setup if the process stops here.
            self.store.remove(SETUP_TOKEN_HASH_KEY)

    def allow_login_attempt(self):
        with self._login_attempt_lock:
            now = time.time()
            earliest_allowed = now - LOGIN_ATTEMPT_WINDOW_SECONDS
            recent_attempts = [
                float(timestamp)
                for timestamp in type(self)._login_attempt_timestamps
                if earliest_allowed < timestamp <= now
            ]
            if len(recent_attempts) >= MAX_LOGIN_ATTEMPTS:
                type(self)._login_attempt_timestamps = recent_attempts
                retry_after = math.ceil(
                    min(recent_attempts) + LOGIN_ATTEMPT_WINDOW_SECONDS - now
                )
                return False, max(1, retry_after)

            recent_attempts.append(now)
            type(self)._login_attempt_timestamps = recent_attempts
            return True, 0

    def verify_password(self, password):
        if not isinstance(password, str) or len(password) > MAX_PASSWORD_LENGTH:
            return False

        password_hash = self.store.get(ADMIN_PASSWORD_HASH_KEY)
        if not password_hash:
            return False

        try:
            return self.password_hasher.verify(password_hash, password)
        except VerifyMismatchError:
            return False

    @staticmethod
    def _hash_setup_token(setup_token):
        if not isinstance(setup_token, str):
            setup_token = ""
        # Setup tokens have high randomness, so a fast digest is sufficient here.
        return hashlib.sha256(setup_token.encode("utf-8")).hexdigest()

    @staticmethod
    def _validate_password(password):
        if not isinstance(password, str) or not (
            MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH
        ):
            raise ValueError(
                f"Password must be between {MIN_PASSWORD_LENGTH} and "
                f"{MAX_PASSWORD_LENGTH} characters"
            )
