"""
User model representing a system user (admin or cashier).
"""


class User:
    """Represents a user of the M-Duka POS system."""

    def __init__(self, user_id, username, password_hash, role, full_name, created_at):
        """Initialize a User instance.

        Args:
            user_id: Unique identifier for the user.
            username: Login username.
            password_hash: bcrypt hash of the password.
            role: Either 'admin' or 'cashier'.
            full_name: User's full name for display.
            created_at: ISO 8601 timestamp of user creation.
        """
        self.user_id = user_id
        self.username = username
        self.password_hash = password_hash
        self.role = role
        self.full_name = full_name
        self.created_at = created_at

    def to_dict(self) -> dict:
        """Return a dictionary representation of the user."""
        return {
            "user_id": self.user_id,
            "username": self.username,
            "password_hash": self.password_hash,
            "role": self.role,
            "full_name": self.full_name,
            "created_at": self.created_at,
        }

    def is_admin(self) -> bool:
        """Return True if the user has admin role."""
        return self.role == "admin"

    def __str__(self) -> str:
        return f"User(id={self.user_id}, username={self.username}, role={self.role})"
