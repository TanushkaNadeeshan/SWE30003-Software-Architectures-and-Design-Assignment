"""
Payment hierarchy for the Online Bookstore System.

Payment is an abstract base class. Concrete subclasses implement
the Strategy pattern — each provides a different payment mechanism
but exposes the same interface to OrderManager.

PaymentFactory implements the Factory Method pattern, decoupling
OrderManager from concrete payment types.

Reference: Gamma et al. (1994). Design Patterns. Addison-Wesley.
"""

from abc import ABC, abstractmethod


class Payment(ABC):
    """
    Abstract base class for all payment types.
    Defines the interface that OrderManager uses.
    """

    STATUSES = ("pending", "success", "failed")

    def __init__(self, amount: float):
        self._amount = amount
        self._status = "pending"

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def status(self) -> str:
        return self._status

    @abstractmethod
    def process(self) -> bool:
        """
        Attempt to process the payment.
        Returns True on success, False on failure.
        """

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}"
            f"(amount=${self._amount:.2f}, status={self._status!r})"
        )


class CardPayment(Payment):
    """
    Simulates a credit/debit card payment.
    In a production system this would call an external card gateway.
    """

    def __init__(self, amount: float, card_last4: str = "0000"):
        super().__init__(amount)
        self._card_last4 = card_last4

    def process(self) -> bool:
        """Simulate a successful card payment."""
        print(f"  Processing card payment (ending {self._card_last4})...")
        print(f"  Payment of ${self._amount:.2f} approved.")
        self._status = "success"
        return True


class PayPalPayment(Payment):
    """
    Simulates a PayPal payment flow.
    In production this would redirect the user to PayPal and await callback.
    """

    def __init__(self, amount: float, paypal_email: str = ""):
        super().__init__(amount)
        self._paypal_email = paypal_email

    def process(self) -> bool:
        """Simulate a successful PayPal payment."""
        print(f"  Processing PayPal payment for {self._paypal_email or 'account'}...")
        print(f"  Payment of ${self._amount:.2f} confirmed via PayPal.")
        self._status = "success"
        return True


class BankTransfer(Payment):
    """
    Simulates a manual bank transfer.
    In production the order would remain pending until an admin confirms receipt.
    For this implementation, transfer is auto-confirmed.
    """

    def process(self) -> bool:
        """Simulate a bank transfer confirmation."""
        print(f"  Bank transfer of ${self._amount:.2f} received and confirmed.")
        self._status = "success"
        return True


class PaymentFactory:
    """
    Creates Payment objects of the requested type.
    Isolates OrderManager from concrete Payment subclasses.
    """

    _registry = {
        "card": CardPayment,
        "paypal": PayPalPayment,
        "bank": BankTransfer,
    }

    @classmethod
    def create(cls, payment_type: str, amount: float, **kwargs) -> Payment:
        """
        Return a Payment instance for the given type string.

        Args:
            payment_type: One of 'card', 'paypal', 'bank'.
            amount: The total amount to charge.
            **kwargs: Extra arguments forwarded to the concrete class.

        Raises:
            ValueError: If the payment type is not recognised.
        """
        key = payment_type.lower().strip()
        if key not in cls._registry:
            raise ValueError(
                f"Unknown payment type: {payment_type!r}. "
                f"Available: {list(cls._registry.keys())}"
            )
        return cls._registry[key](amount, **kwargs)

    @classmethod
    def available_types(cls) -> list:
        """Return the list of available payment type strings."""
        return list(cls._registry.keys())
