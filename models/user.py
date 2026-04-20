"""
User Model — OOP representation of a student user.
Handles registration, authentication, and profile management.
"""

from werkzeug.security import generate_password_hash, check_password_hash
from db_setup import get_connection


class User:
    """Represents a student user in the system."""

    def __init__(self, id=None, username=None, email=None, password_hash=None, created_at=None):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.created_at = created_at

    def set_password(self, password):
        """Hash and store the password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify a password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def save(self):
        """Insert a new user into the database."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (self.username, self.email, self.password_hash)
        )
        conn.commit()
        self.id = cursor.lastrowid
        conn.close()
        return self

    def to_dict(self):
        """Serialize user to dictionary (excludes password)."""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': str(self.created_at) if self.created_at else None
        }

    # ── Class Methods (finders) ──────────────────────────────────

    @classmethod
    def find_by_id(cls, user_id):
        """Find a user by their ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return cls(**dict(row))
        return None

    @classmethod
    def find_by_username(cls, username):
        """Find a user by username."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return cls(**dict(row))
        return None

    @classmethod
    def find_by_email(cls, email):
        """Find a user by email."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return cls(**dict(row))
        return None
