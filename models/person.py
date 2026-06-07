"""
Person hierarchy for the Online Bookstore System.

Contains the abstract Person base class and its two concrete subclasses:
Customer and Administrator.
"""

from abc import ABC, abstractmethod


class Person(ABC):
    """
    Abstract base class for all people who interact with the system.
    Holds shared attributes: id, name, email, and address.
    """

    def __init__(self, user_id: int, name: str, email: str, address: str = ""):
        self._id = user_id
        self._name = name
        self._email = email
        self._address = address

    @property
    def id(self) -> int:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def email(self) -> str:
        return self._email

    @property
    def address(self) -> str:
        return self._address

    @address.setter
    def address(self, value: str) -> None:
        self._address = value

    @abstractmethod
    def get_role(self) -> str:
        """Return the role string for this person."""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self._id}, name={self._name!r})"


class Customer(Person):
    """
    Represents a registered customer who can browse books,
    manage a shopping cart, and place orders.
    """

    def get_role(self) -> str:
        return "customer"


class Administrator(Person):
    """
    Represents a bookstore administrator who can manage the catalogue,
    update inventory, and review orders.
    """

    def get_role(self) -> str:
        return "admin"
