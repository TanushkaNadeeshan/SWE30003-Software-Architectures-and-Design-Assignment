"""
main.py — Entry point for the Favourite Books Online Bookstore System.

Bootstrap sequence (mirrors Assignment 2 design):
  1. Database (singleton)
  2. AuthService
  3. Catalogue
  4. NotificationService
  5. OrderManager
  6. Main UI loop

Coding standard: PEP 8 (Python Software Foundation, 2001).
Reference: https://peps.python.org/pep-0008/
"""

import sys
import os

# Allow imports from the bookstore root
sys.path.insert(0, os.path.dirname(__file__))

from db.database import Database
from services.auth_service import AuthService
from services.catalogue import Catalogue
from services.order_manager import OrderManager
from services.notification_service import NotificationService
from models.person import Customer, Administrator
from ui.customer_ui import customer_menu
from ui.admin_ui import admin_menu


def bootstrap() -> tuple:
    """
    Initialise all system components in dependency order.
    Returns (auth_service, catalogue, order_manager).
    """
    # 1. Database — must come first; everything depends on it
    db = Database()
    db.connect("bookstore.db")

    # 2. AuthService
    auth = AuthService(db)

    # 3. Catalogue
    catalogue = Catalogue(db)

    # 4. NotificationService
    notifier = NotificationService()

    # 5. OrderManager
    order_manager = OrderManager(db, catalogue, notifier)

    # Seed a default admin account on first run
    auth.seed_admin(
        name="Admin",
        email="admin@favouritebooks.com",
        password="admin123",
    )

    # Seed sample books on first run
    _seed_books(db, catalogue)

    return auth, catalogue, order_manager


def _seed_books(db: Database, catalogue: Catalogue) -> None:
    """Add sample books if the database is empty."""
    existing = db.fetch_one("SELECT COUNT(*) as c FROM books")
    if existing and existing["c"] > 0:
        return  # already seeded

    sample_books = [
        ("The Great Gatsby", "F. Scott Fitzgerald", 19.99, 10,
         "978-0-7432-7356-5", "Fiction",
         "A novel about the American Dream set in the Jazz Age."),
        ("To Kill a Mockingbird", "Harper Lee", 17.99, 8,
         "978-0-06-112008-4", "Fiction",
         "A story of racial injustice and childhood innocence in the American South."),
        ("1984", "George Orwell", 15.99, 15,
         "978-0-452-28423-4", "Dystopian Fiction",
         "A dystopian novel about totalitarianism and mass surveillance."),
        ("Clean Code", "Robert C. Martin", 49.99, 5,
         "978-0-13-235088-4", "Technology",
         "A handbook of agile software craftsmanship."),
        ("The Pragmatic Programmer", "David Thomas & Andrew Hunt", 54.99, 6,
         "978-0-13-595705-9", "Technology",
         "Timeless lessons on software engineering best practices."),
        ("Pride and Prejudice", "Jane Austen", 14.99, 12,
         "978-0-14-143951-8", "Classic Fiction",
         "A romantic novel of manners set in early 19th-century England."),
    ]

    for title, author, price, qty, isbn, category, description in sample_books:
        catalogue.add_book(title, author, price, qty, isbn, category, description)


def _separator(char: str = "=", width: int = 44) -> None:
    print(char * width)


def main_menu(auth: AuthService, catalogue: Catalogue, order_manager: OrderManager) -> None:
    """Top-level menu: login or register."""
    while True:
        _separator()
        print("   FAVOURITE BOOKS — ONLINE BOOKSTORE")
        _separator()
        print("  1. Login")
        print("  2. Register as a new customer")
        print("  3. Exit")
        _separator("-")
        choice = input("  Choose an option: ").strip()

        if choice == "1":
            _login_flow(auth, catalogue, order_manager)
        elif choice == "2":
            _register_flow(auth)
        elif choice == "3":
            print("\n  Thank you for visiting Favourite Books. Goodbye!\n")
            break
        else:
            print("  Invalid option. Please enter 1, 2, or 3.")


def _login_flow(auth: AuthService, catalogue: Catalogue, order_manager: OrderManager) -> None:
    """Handle login and route to the correct menu."""
    _separator()
    print("   LOGIN")
    _separator("-")
    email = input("  Email: ").strip()
    password = input("  Password: ").strip()

    user = auth.login(email, password)
    if user is None:
        input("  Press Enter to continue...")
        return

    print(f"\n  Login successful. Welcome, {user.name}!")

    if isinstance(user, Administrator):
        admin_menu(user, catalogue)
    elif isinstance(user, Customer):
        customer_menu(user, catalogue, order_manager)


def _register_flow(auth: AuthService) -> None:
    """Handle new customer registration."""
    _separator()
    print("   REGISTER")
    _separator("-")
    name = input("  Full name: ").strip()
    email = input("  Email: ").strip()
    password = input("  Password (min 6 chars): ").strip()
    address = input("  Delivery address: ").strip()

    customer = auth.register_customer(name, email, password, address)
    if customer:
        print(f"\n  Account created successfully! You can now log in, {customer.name}.")
    input("  Press Enter to continue...")


if __name__ == "__main__":
    print("\n  Starting Favourite Books Online Bookstore System...\n")
    auth, catalogue, order_manager = bootstrap()
    main_menu(auth, catalogue, order_manager)
