"""
Admin UI for the Online Bookstore System.

Text-based menus for administrator-facing features:
- View all books (active and inactive)
- Add a new book
- Update book details
- Deactivate a book
- Update stock levels
"""

from models.person import Administrator
from services.catalogue import Catalogue


def _separator(char: str = "-", width: int = 44) -> None:
    print(char * width)


def _header(title: str) -> None:
    _separator("=")
    print(f"  {title}")
    _separator("=")


def admin_menu(admin: Administrator, catalogue: Catalogue) -> None:
    """Main menu loop for a logged-in administrator."""
    while True:
        _header(f"Admin Panel — {admin.name}")
        print("  1. View all books")
        print("  2. Add a new book")
        print("  3. Update book details")
        print("  4. Deactivate a book")
        print("  5. Update stock")
        print("  6. Logout")
        _separator()
        choice = input("  Choose an option: ").strip()

        if choice == "1":
            view_all_books(catalogue)
        elif choice == "2":
            add_book(catalogue)
        elif choice == "3":
            update_book(catalogue)
        elif choice == "4":
            deactivate_book(catalogue)
        elif choice == "5":
            update_stock(catalogue)
        elif choice == "6":
            print(f"\n  Goodbye, {admin.name}!\n")
            break
        else:
            print("  Invalid option. Please try again.")


def view_all_books(catalogue: Catalogue) -> None:
    """Display all books including inactive ones."""
    _header("All Books (Admin View)")
    books = catalogue.get_all_books_admin()

    if not books:
        print("  No books in the system.")
        input("  Press Enter to go back...")
        return

    for book, stock in books:
        status = "ACTIVE" if book.is_active else "INACTIVE"
        print(
            f"  [{book.id}] {book.title} by {book.author} "
            f"— ${book.price:.2f}  |  Stock: {stock}  |  {status}"
        )
    _separator()
    input("  Press Enter to go back...")


def add_book(catalogue: Catalogue) -> None:
    """Prompt admin to enter details for a new book."""
    _header("Add New Book")

    title = input("  Title: ").strip()
    author = input("  Author: ").strip()

    price_str = input("  Price ($): ").strip()
    try:
        price = float(price_str)
    except ValueError:
        print("  Error: Invalid price. Must be a number.")
        input("  Press Enter to go back...")
        return

    qty_str = input("  Initial stock quantity: ").strip()
    if not qty_str.isdigit():
        print("  Error: Quantity must be a whole number.")
        input("  Press Enter to go back...")
        return
    quantity = int(qty_str)

    isbn = input("  ISBN (optional): ").strip()
    category = input("  Category (optional): ").strip()
    description = input("  Description (optional): ").strip()

    _separator()
    catalogue.add_book(title, author, price, quantity, isbn, category, description)
    input("  Press Enter to go back...")


def update_book(catalogue: Catalogue) -> None:
    """Prompt admin to update fields of an existing book."""
    _header("Update Book")
    _list_books_brief(catalogue)

    book_id_str = input("  Enter book ID to update: ").strip()
    if not book_id_str.isdigit():
        print("  Invalid ID.")
        input("  Press Enter to go back...")
        return

    book_id = int(book_id_str)
    result = catalogue.get_book_by_id(book_id)
    if result is None:
        print(f"  Book #{book_id} not found.")
        input("  Press Enter to go back...")
        return

    book, stock = result
    print(f"\n  Editing: {book.title} by {book.author}")
    print("  Leave a field blank to keep the current value.\n")

    new_title = input(f"  Title [{book.title}]: ").strip()
    new_author = input(f"  Author [{book.author}]: ").strip()
    new_price_str = input(f"  Price [${book.price:.2f}]: ").strip()
    new_category = input(f"  Category [{book.category or 'N/A'}]: ").strip()
    new_description = input(f"  Description: ").strip()

    fields = {}
    if new_title:
        fields["title"] = new_title
    if new_author:
        fields["author"] = new_author
    if new_price_str:
        try:
            fields["price"] = float(new_price_str)
        except ValueError:
            print("  Invalid price — skipped.")
    if new_category:
        fields["category"] = new_category
    if new_description:
        fields["description"] = new_description

    if fields:
        catalogue.update_book(book_id, **fields)
    else:
        print("  No changes made.")

    input("  Press Enter to go back...")


def deactivate_book(catalogue: Catalogue) -> None:
    """Mark a book as inactive so it no longer appears in the catalogue."""
    _header("Deactivate Book")
    _list_books_brief(catalogue)

    book_id_str = input("  Enter book ID to deactivate: ").strip()
    if not book_id_str.isdigit():
        print("  Invalid ID.")
        input("  Press Enter to go back...")
        return

    confirm = input(f"  Confirm deactivate book #{book_id_str}? (y/n): ").strip().lower()
    if confirm != "y":
        print("  Cancelled.")
        input("  Press Enter to go back...")
        return

    catalogue.deactivate_book(int(book_id_str))
    input("  Press Enter to go back...")


def update_stock(catalogue: Catalogue) -> None:
    """Set the stock quantity for a book."""
    _header("Update Stock")
    _list_books_brief(catalogue)

    book_id_str = input("  Enter book ID to update stock: ").strip()
    if not book_id_str.isdigit():
        print("  Invalid ID.")
        input("  Press Enter to go back...")
        return

    qty_str = input("  New stock quantity: ").strip()
    if not qty_str.isdigit():
        print("  Invalid quantity.")
        input("  Press Enter to go back...")
        return

    catalogue.update_stock(int(book_id_str), int(qty_str))
    input("  Press Enter to go back...")


def _list_books_brief(catalogue: Catalogue) -> None:
    """Print a short list of all books for reference."""
    books = catalogue.get_all_books_admin()
    if not books:
        print("  No books in the system.\n")
        return
    for book, stock in books:
        status = "" if book.is_active else " [INACTIVE]"
        print(f"  [{book.id}] {book.title}{status} — Stock: {stock}")
    _separator()
