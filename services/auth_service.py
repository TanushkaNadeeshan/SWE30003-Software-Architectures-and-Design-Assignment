"""
AuthService for the Online Bookstore System.

Handles customer registration, login for both customers and administrators,
and session management. Passwords are stored as SHA-256 hashes — never plain text.
"""

import hashlib
from typing import Optional

from db.database import Database
from models.person import Customer, Administrator, Person


class AuthService:
    """
    Manages authentication and registration for all users.
    Centralises password handling so it stays out of the Person hierarchy.
    """

    def __init__(self, db: Database):
        self._db = db

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _hash_password(password: str) -> str:
        """Return a SHA-256 hex digest of the given password."""
        return hashlib.sha256(password.encode()).hexdigest()

    def _email_exists(self, email: str) -> bool:
        """Return True if the email is already registered."""
        row = self._db.fetch_one(
            "SELECT id FROM users WHERE email = ?", (email.strip().lower(),)
        )
        return row is not None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def register_customer(
        self, name: str, email: str, password: str, address: str = ""
    ) -> Optional[Customer]:
        """
        Register a new customer account.

        Returns the new Customer on success, or None if validation fails.
        """
        name = name.strip()
        email = email.strip().lower()
        address = address.strip()

        # Validate inputs
        if not name:
            print("  Error: Name cannot be blank.")
            return None
        if not email or "@" not in email:
            print("  Error: Please enter a valid email address.")
            return None
        if len(password) < 6:
            print("  Error: Password must be at least 6 characters.")
            return None
        if self._email_exists(email):
            print("  Error: An account with that email already exists. Please log in.")
            return None

        hashed = self._hash_password(password)
        cursor = self._db.execute(
            "INSERT INTO users (name, email, password, address, role) "
            "VALUES (?, ?, ?, ?, 'customer')",
            (name, email, hashed, address),
        )
        return Customer(cursor.lastrowid, name, email, address)

    def login(self, email: str, password: str) -> Optional[Person]:
        """
        Authenticate a user by email and password.

        Returns a Customer or Administrator on success, or None on failure.
        """
        email = email.strip().lower()
        hashed = self._hash_password(password)

        row = self._db.fetch_one(
            "SELECT id, name, email, address, role FROM users "
            "WHERE email = ? AND password = ?",
            (email, hashed),
        )
        if row is None:
            print("  Error: Incorrect email or password.")
            return None

        if row["role"] == "admin":
            return Administrator(row["id"], row["name"], row["email"], row["address"])
        return Customer(row["id"], row["name"], row["email"], row["address"])

    def seed_admin(self, name: str, email: str, password: str) -> None:
        """
        Create an administrator account if one does not already exist.
        Called once during system bootstrap.
        """
        email = email.strip().lower()
        if not self._email_exists(email):
            hashed = self._hash_password(password)
            self._db.execute(
                "INSERT INTO users (name, email, password, address, role) "
                "VALUES (?, ?, ?, '', 'admin')",
                (name, email, hashed),
            )
