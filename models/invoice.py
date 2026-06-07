"""
Invoice model for the Online Bookstore System.

Invoices are immutable records generated after successful payment.
They serve as official proof of transaction and cannot be altered.
"""

from datetime import datetime


class Invoice:
    """
    An immutable transaction record generated upon successful payment.
    References the Order, Customer, and total charged.
    """

    def __init__(
        self,
        invoice_id: int,
        order_id: int,
        customer_id: int,
        total: float,
        created_at: str = None,
    ):
        self._id = invoice_id
        self._order_id = order_id
        self._customer_id = customer_id
        self._total = total
        self._created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @property
    def id(self) -> int:
        return self._id

    @property
    def order_id(self) -> int:
        return self._order_id

    @property
    def customer_id(self) -> int:
        return self._customer_id

    @property
    def total(self) -> float:
        return self._total

    @property
    def created_at(self) -> str:
        return self._created_at

    def display(self) -> str:
        """Return a formatted invoice string for display or printing."""
        border = "=" * 44
        return (
            f"\n{border}\n"
            f"        FAVOURITE BOOKS — INVOICE\n"
            f"{border}\n"
            f"  Invoice #  : {self._id}\n"
            f"  Order #    : {self._order_id}\n"
            f"  Date       : {self._created_at}\n"
            f"  Total Paid : ${self._total:.2f}\n"
            f"{border}\n"
            f"  Thank you for your purchase!\n"
            f"{border}\n"
        )

    def __repr__(self) -> str:
        return (
            f"Invoice(id={self._id}, order_id={self._order_id}, "
            f"total=${self._total:.2f})"
        )
