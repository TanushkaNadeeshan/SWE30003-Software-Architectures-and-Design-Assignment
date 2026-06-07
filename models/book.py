"""
Book and Inventory models for the Online Bookstore System.

Book holds descriptive metadata for a title.
Inventory tracks the stock count separately from the Book,
keeping the read-heavy browse flow decoupled from write-heavy stock updates.
"""


class Book:
    """
    Represents a single book title available in the catalogue.
    Stores descriptive metadata only — stock is handled by Inventory.
    """

    def __init__(
        self,
        book_id: int,
        title: str,
        author: str,
        price: float,
        isbn: str = "",
        category: str = "",
        description: str = "",
        is_active: bool = True,
    ):
        self._id = book_id
        self._title = title
        self._author = author
        self._price = price
        self._isbn = isbn
        self._category = category
        self._description = description
        self._is_active = is_active

    @property
    def id(self) -> int:
        return self._id

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = value

    @property
    def author(self) -> str:
        return self._author

    @author.setter
    def author(self, value: str) -> None:
        self._author = value

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        if value < 0:
            raise ValueError("Price cannot be negative.")
        self._price = value

    @property
    def isbn(self) -> str:
        return self._isbn

    @property
    def category(self) -> str:
        return self._category

    @category.setter
    def category(self, value: str) -> None:
        self._category = value

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        self._description = value

    @property
    def is_active(self) -> bool:
        return self._is_active

    @is_active.setter
    def is_active(self, value: bool) -> None:
        self._is_active = value

    def display_summary(self) -> str:
        """Return a short one-line summary for catalogue listings."""
        status = "In Stock" if self._is_active else "Unavailable"
        return (
            f"[{self._id}] {self._title} by {self._author} "
            f"— ${self._price:.2f} ({status})"
        )

    def display_details(self) -> str:
        """Return a full detail view for the book detail page."""
        lines = [
            f"Title     : {self._title}",
            f"Author    : {self._author}",
            f"ISBN      : {self._isbn or 'N/A'}",
            f"Category  : {self._category or 'N/A'}",
            f"Price     : ${self._price:.2f}",
            f"Description: {self._description or 'No description available.'}",
        ]
        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"Book(id={self._id}, title={self._title!r})"


class Inventory:
    """
    Tracks the stock quantity for each Book.
    Decoupled from Book to allow independent update frequencies.
    """

    def __init__(self, book_id: int, quantity: int):
        self._book_id = book_id
        self._quantity = quantity

    @property
    def book_id(self) -> int:
        return self._book_id

    @property
    def quantity(self) -> int:
        return self._quantity

    def is_available(self, requested: int = 1) -> bool:
        """Return True if at least `requested` units are in stock."""
        return self._quantity >= requested

    def reserve(self, amount: int) -> None:
        """Decrease stock by `amount` when an order is placed."""
        if amount > self._quantity:
            raise ValueError(
                f"Cannot reserve {amount} units — only {self._quantity} in stock."
            )
        self._quantity -= amount

    def restock(self, amount: int) -> None:
        """Increase stock by `amount` when new copies arrive."""
        if amount <= 0:
            raise ValueError("Restock amount must be positive.")
        self._quantity += amount

    def __repr__(self) -> str:
        return f"Inventory(book_id={self._book_id}, quantity={self._quantity})"
