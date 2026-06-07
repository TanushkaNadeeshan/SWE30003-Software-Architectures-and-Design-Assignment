"""
NotificationService for the Online Bookstore System.

In production this would send emails and SMS.
For this implementation notifications are printed to the console,
keeping business classes (Order, Invoice, Delivery) decoupled
from notification delivery mechanisms.
"""


class NotificationService:
    """
    Sends notifications to customers and administrators.
    Decouples notification logic from all business classes.
    """

    def notify(self, recipient_name: str, subject: str, message: str) -> None:
        """Print a formatted notification to the console."""
        print(f"\n  [NOTIFICATION → {recipient_name}]")
        print(f"  Subject : {subject}")
        print(f"  Message : {message}\n")

    def order_confirmed(self, customer_name: str, order_id: int) -> None:
        """Notify customer that their order has been confirmed."""
        self.notify(
            customer_name,
            "Order Confirmed",
            f"Your order #{order_id} has been placed successfully.",
        )

    def payment_received(self, customer_name: str, order_id: int, amount: float) -> None:
        """Notify customer that payment was received."""
        self.notify(
            customer_name,
            "Payment Received",
            f"We received your payment of ${amount:.2f} for order #{order_id}.",
        )

    def invoice_ready(self, customer_name: str, invoice_id: int) -> None:
        """Notify customer that their invoice is ready."""
        self.notify(
            customer_name,
            "Invoice Ready",
            f"Invoice #{invoice_id} is now available for your records.",
        )
