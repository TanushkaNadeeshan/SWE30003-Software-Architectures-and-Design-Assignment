"""
Order and OrderItem models for the Online Bookstore System.

Order represents a confirmed purchase.
OrderItem captures book reference, quantity, and price-at-time-of-purchase
so historical accuracy is preserved even if book prices change later.
"""

from datetime import datetime
from typing import List


class OrderItem:
    """
    A single line within an Order.
    Stores the book id, title, quantity ordered, and the unit price
    at the time of purchase (not the current book price).
    """

    def __init__(
        self,
        item_id: int,
        order_id: int,
        book_id: int,
        title: str,
        quantity: int,
        unit_price: float,
    ):
        self._id = item_id
        self._order_id = order_id
        self._book_id = book_id
        self._title = title
        self._quantity = quantity
        self._unit_price = unit_price

    @property
    def id(self) -> int:
        return self._id

    @property
    def book_id(self) -> int:
        return self._book_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def quantity(self) -> int:
        return self._quantity

    @property
    def unit_price(self) -> float:
        return self._unit_price

    def subtotal(self) -> float:
        """Return the line total for this item."""
        return self._quantity * self._unit_price

    def __repr__(self) -> str:
        return (
            f"OrderItem(book_id={self._book_id}, "
            f"qty={self._quantity}, price=${self._unit_price:.2f})"
        )


class Order:
    """
    Represents a confirmed purchase by a customer.
    Once created, only the status field may change.
    """

    STATUSES = ("pending", "paid", "dispatched", "delivered", "cancelled")

    def __init__(
        self,
        order_id: int,
        customer_id: int,
        total: float,
        status: str = "pending",
        created_at: str = None,
        items: List[OrderItem] = None,
    ):
        self._id = order_id
        self._customer_id = customer_id
        self._total = total
        self._status = status
        self._created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._items: List[OrderItem] = items or []

    @property
    def id(self) -> int:
        return self._id

    @property
    def customer_id(self) -> int:
        return self._customer_id

    @property
    def total(self) -> float:
        return self._total

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        if value not in self.STATUSES:
            raise ValueError(f"Invalid order status: {value!r}")
        self._status = value

    @property
    def created_at(self) -> str:
        return self._created_at

    @property
    def items(self) -> List[OrderItem]:
        return list(self._items)

    def calculate_total(self) -> float:
        """Recalculate total from line items."""
        return sum(item.subtotal() for item in self._items)

    def display(self) -> str:
        """Return a formatted order summary string."""
        lines = [
            f"Order #{self._id}  |  Status: {self._status.upper()}",
            f"Placed: {self._created_at}",
            "-" * 40,
        ]
        for item in self._items:
            lines.append(
                f"  {item.title} x{item.quantity} @ ${item.unit_price:.2f}"
                f"  =  ${item.subtotal():.2f}"
            )
        lines.append("-" * 40)
        lines.append(f"  TOTAL: ${self._total:.2f}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"Order(id={self._id}, status={self._status!r}, total=${self._total:.2f})"
