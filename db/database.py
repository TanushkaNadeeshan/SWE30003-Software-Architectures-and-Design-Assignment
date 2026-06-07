"""
Database module for the Online Bookstore System.

Implements the Singleton pattern to ensure a single shared SQLite connection.
Reference: Gamma et al. (1994). Design Patterns. Addison-Wesley.
"""

import sqlite3
import os


class Database:
    """
    Singleton database class. Provides a single shared SQLite connection
    to all other classes in the system.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._connection = None
        return cls._instance

    def connect(self, db_path: str = "bookstore.db") -> None:
        """Open the SQLite connection and initialise all tables."""
        self._connection = sqlite3.connect(db_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._init_tables()

    def _init_tables(self) -> None:
        """Create all required tables if they do not already exist."""
        cursor = self._connection.cursor()

        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                email       TEXT    NOT NULL UNIQUE,
                password    TEXT    NOT NULL,
                address     TEXT,
                role        TEXT    NOT NULL DEFAULT 'customer'
            );

            CREATE TABLE IF NOT EXISTS books (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT    NOT NULL,
                author      TEXT    NOT NULL,
                isbn        TEXT,
                category    TEXT,
                description TEXT,
                price       REAL    NOT NULL,
                is_active   INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS inventory (
                book_id     INTEGER PRIMARY KEY,
                quantity    INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (book_id) REFERENCES books(id)
            );

            CREATE TABLE IF NOT EXISTS cart_items (
                customer_id INTEGER NOT NULL,
                book_id     INTEGER NOT NULL,
                quantity    INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (customer_id, book_id),
                FOREIGN KEY (customer_id) REFERENCES users(id),
                FOREIGN KEY (book_id)     REFERENCES books(id)
            );

            CREATE TABLE IF NOT EXISTS orders (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                total       REAL    NOT NULL,
                status      TEXT    NOT NULL DEFAULT 'pending',
                created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (customer_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id    INTEGER NOT NULL,
                book_id     INTEGER NOT NULL,
                title       TEXT    NOT NULL,
                quantity    INTEGER NOT NULL,
                unit_price  REAL    NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id)
            );

            CREATE TABLE IF NOT EXISTS invoices (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id    INTEGER NOT NULL UNIQUE,
                customer_id INTEGER NOT NULL,
                total       REAL    NOT NULL,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (order_id)    REFERENCES orders(id),
                FOREIGN KEY (customer_id) REFERENCES users(id)
            );
        """)
        self._connection.commit()

    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a write query and return the cursor."""
        cursor = self._connection.cursor()
        cursor.execute(query, params)
        self._connection.commit()
        return cursor

    def fetch_one(self, query: str, params: tuple = ()):
        """Execute a read query and return a single row."""
        cursor = self._connection.cursor()
        cursor.execute(query, params)
        return cursor.fetchone()

    def fetch_all(self, query: str, params: tuple = ()) -> list:
        """Execute a read query and return all rows."""
        cursor = self._connection.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()

    def close(self) -> None:
        """Close the database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None
