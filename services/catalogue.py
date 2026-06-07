"""
Catalogue service for the Online Bookstore System.

The Catalogue is the single point of entry for all book browsing,
searching, and administrative catalogue management.
It coordinates between Book objects and the Inventory.
"""

from typing import List, Optional, Tuple

from db.database import Database
from models.book import Book, Inventory


class Catalogue:
    """
    Manages the collection of books available in the online bookstore.
    Provides browsing, searching, and CRUD operations for administrators.
    """

    def __init__(self, db: Database):
        self._db = db

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _row_to_book(self, row) -> Book:
        """Convert a database row to a Book object."""
        return Book(
            book_id=row["id"],
            title=row["title"],
            author=row["author"],
            price=row["price"],
            isbn=row["isbn"] or "",
            category=row["category"] or "",
            description=row["description"] or "",
            is_active=bool(row["is_active"]),
        )

    # ------------------------------------------------------------------
    # Customer-facing browsing
    # ------------------------------------------------------------------

    def get_all_active(self) -> List[Tuple[Book, int]]:
        """
        Return all active books paired with their current stock quantity.
        Used for catalogue browsing.
        """
        rows = self._db.fetch_all(
            """
            SELECT b.*, COALESCE(i.quantity, 0) AS stock
            FROM books b
            LEFT JOIN inventory i ON b.id = i.book_id
            WHERE b.is_active = 1
            ORDER BY b.title
            """
        )
        return [(self._row_to_book(r), r["stock"]) for r in rows]

    def search(self, keyword: str) -> List[Tuple[Book, int]]:
        """
        Search active books by title or author keyword.
        Returns a list of (Book, stock) tuples.
        """
        kw = f"%{keyword.strip()}%"
        rows = self._db.fetch_all(
            """
            SELECT b.*, COALESCE(i.quantity, 0) AS stock
            FROM books b
            LEFT JOIN inventory i ON b.id = i.book_id
            WHERE b.is_active = 1
              AND (b.title LIKE ? OR b.author LIKE ?)
            ORDER BY b.title
            """,
            (kw, kw),
        )
        return [(self._row_to_book(r), r["stock"]) for r in rows]

    def get_book_by_id(self, book_id: int) -> Optional[Tuple[Book, int]]:
        """
        Return a single (Book, stock) tuple by id, or None if not found.
        """
        row = self._db.fetch_one(
            """
            SELECT b.*, COALESCE(i.quantity, 0) AS stock
            FROM books b
            LEFT JOIN inventory i ON b.id = i.book_id
            WHERE b.id = ?
            """,
            (book_id,),
        )
        if row is None:
            return None
        return self._row_to_book(row), row["stock"]

    def get_inventory(self, book_id: int) -> Optional[Inventory]:
        """Return the Inventory object for a given book id."""
        row = self._db.fetch_one(
            "SELECT book_id, quantity FROM inventory WHERE book_id = ?",
            (book_id,),
        )
        if row is None:
            return None
        return Inventory(row["book_id"], row["quantity"])

    # ------------------------------------------------------------------
    # Admin catalogue management
    # ------------------------------------------------------------------

    def add_book(
        self,
        title: str,
        author: str,
        price: float,
        quantity: int,
        isbn: str = "",
        category: str = "",
        description: str = "",
    ) -> Optional[Book]:
        """
        Add a new book to the catalogue with an initial stock level.
        Returns the created Book, or None if validation fails.
        """
        title = title.strip()
        author = author.strip()

        if not title:
            print("  Error: Title cannot be blank.")
            return None
        if not author:
            print("  Error: Author cannot be blank.")
            return None
        if price <= 0:
            print("  Error: Price must be greater than zero.")
            return None
        if quantity < 0:
            print("  Error: Initial quantity cannot be negative.")
            return None

        cursor = self._db.execute(
            "INSERT INTO books (title, author, isbn, category, description, price) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (title, author, isbn, category, description, price),
        )
        book_id = cursor.lastrowid

        self._db.execute(
            "INSERT INTO inventory (book_id, quantity) VALUES (?, ?)",
            (book_id, quantity),
        )
        print(f"  Book '{title}' added with {quantity} copies in stock.")
        return Book(book_id, title, author, price, isbn, category, description)

    def update_book(self, book_id: int, **fields) -> bool:
        """
        Update one or more fields of an existing book.
        Accepted fields: title, author, price, category, description, isbn.
        Returns True on success, False if book not found or validation fails.
        """
        result = self.get_book_by_id(book_id)
        if result is None:
            print(f"  Error: Book #{book_id} not found.")
            return False

        allowed = {"title", "author", "price", "category", "description", "isbn"}
        updates = {k: v for k, v in fields.items() if k in allowed}

        if not updates:
            print("  No valid fields to update.")
            return False

        if "price" in updates and updates["price"] <= 0:
            print("  Error: Price must be greater than zero.")
            return False

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [book_id]
        self._db.execute(f"UPDATE books SET {set_clause} WHERE id = ?", values)
        print(f"  Book #{book_id} updated.")
        return True

    def deactivate_book(self, book_id: int) -> bool:
        """
        Mark a book as inactive (removed from catalogue).
        Inactive books are hidden from customers but not deleted from the database.
        Returns True on success.
        """
        result = self.get_book_by_id(book_id)
        if result is None:
            print(f"  Error: Book #{book_id} not found.")
            return False
        self._db.execute("UPDATE books SET is_active = 0 WHERE id = ?", (book_id,))
        print(f"  Book #{book_id} deactivated.")
        return True

    def update_stock(self, book_id: int, quantity: int) -> bool:
        """
        Set the stock level for a book directly (admin restock).
        Returns True on success.
        """
        if quantity < 0:
            print("  Error: Quantity cannot be negative.")
            return False
        existing = self._db.fetch_one(
            "SELECT book_id FROM inventory WHERE book_id = ?", (book_id,)
        )
        if existing:
            self._db.execute(
                "UPDATE inventory SET quantity = ? WHERE book_id = ?",
                (quantity, book_id),
            )
        else:
            self._db.execute(
                "INSERT INTO inventory (book_id, quantity) VALUES (?, ?)",
                (book_id, quantity),
            )
        print(f"  Stock for book #{book_id} set to {quantity}.")
        return True

    def get_all_books_admin(self) -> List[Tuple[Book, int]]:
        """
        Return ALL books (active and inactive) for admin management view.
        """
        rows = self._db.fetch_all(
            """
            SELECT b.*, COALESCE(i.quantity, 0) AS stock
            FROM books b
            LEFT JOIN inventory i ON b.id = i.book_id
            ORDER BY b.id
            """
        )
        return [(self._row_to_book(r), r["stock"]) for r in rows]
