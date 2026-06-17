"""
Auth Manager - handles user authentication and session management.
"""
import threading

import bcrypt

from database.db_manager import DatabaseManager
from models.user import User
import config


class AuthManager:
    """Handles authentication, password hashing, and session state."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(AuthManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize the AuthManager."""
        if hasattr(self, "_initialized") and self._initialized:
            return
        self.db = DatabaseManager()
        self._current_user: User | None = None
        self._failed_attempts = 0
        self._locked = False
        self._initialized = True

    def hash_password(self, password: str) -> str:
        """Hash a plaintext password using bcrypt."""
        if not password:
            raise ValueError("Password cannot be empty")
        return bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a plaintext password against a stored bcrypt hash."""
        if not password or not password_hash:
            return False
        try:
            return bcrypt.checkpw(
                password.encode("utf-8"), password_hash.encode("utf-8")
            )
        except (ValueError, TypeError):
            return False

    def login(self, username: str, password: str) -> User | None:
        """Authenticate a user and store the session.

        Returns:
            User on success, None on failure. Sets self._locked after
            MAX_LOGIN_ATTEMPTS failed attempts.
        """
        if self._locked:
            return None
        if not username or not password:
            self._failed_attempts += 1
            self._check_lockout()
            return None

        try:
            row = self.db.fetch_one(
                "SELECT * FROM users WHERE username = ?", (username.strip(),)
            )
        except Exception:
            return None

        if row and self.verify_password(password, row["password_hash"]):
            self._current_user = User(
                user_id=row["user_id"],
                username=row["username"],
                password_hash=row["password_hash"],
                role=row["role"],
                full_name=row["full_name"],
                created_at=row["created_at"],
            )
            self._failed_attempts = 0
            return self._current_user

        self._failed_attempts += 1
        self._check_lockout()
        return None

    def _check_lockout(self):
        """Lock the login if too many failed attempts."""
        if self._failed_attempts >= config.MAX_LOGIN_ATTEMPTS:
            self._locked = True

    def is_locked(self) -> bool:
        """Return True if login is locked."""
        return self._locked

    def reset_lockout(self):
        """Reset failed attempts counter and locked state."""
        self._failed_attempts = 0
        self._locked = False

    def get_attempts(self) -> int:
        """Return number of failed login attempts."""
        return self._failed_attempts

    def logout(self):
        """Clear the current session."""
        self._current_user = None
        self._failed_attempts = 0
        self._locked = False

    def get_current_user(self) -> User | None:
        """Return the currently logged-in user."""
        return self._current_user

    def is_admin(self) -> bool:
        """Return True if the current user is an admin."""
        return self._current_user is not None and self._current_user.is_admin()

    def change_password(
        self, user_id: int, old_password: str, new_password: str
    ) -> bool:
        """Change a user's password after verifying the old password.

        Returns True on success, False otherwise.
        """
        if not new_password or len(new_password) < 4:
            return False
        try:
            row = self.db.fetch_one(
                "SELECT password_hash FROM users WHERE user_id = ?", (user_id,)
            )
            if not row:
                return False
            if not self.verify_password(old_password, row["password_hash"]):
                return False
            new_hash = self.hash_password(new_password)
            self.db.update(
                "users",
                {"password_hash": new_hash},
                "user_id = ?",
                (user_id,),
            )
            if self._current_user and self._current_user.user_id == user_id:
                self._current_user.password_hash = new_hash
            return True
        except Exception:
            return False
