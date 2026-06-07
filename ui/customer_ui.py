"""
Customer UI for the Online Bookstore System.

Text-based menus for customer-facing features:
- Browse and search the catalogue
- View book details
- Manage shopping cart
- Place orders
- View order history
"""

from models.person import Customer
from services.catalogue import Catalogue
from services.order_manager import OrderManager


def _separator(char: str = "-", width: int = 44) -> None:
    print(char * width)


def _header(title: str) -> None:
    _separator("=")
    print(f"  {title}")
    _separator("=")


def customer_menu(customer: Customer, catalogue: Catalogue, order_manager: OrderManager) -> None:
    """Main menu loop for a logged-in customer."""
    while True:
        _header(f"Welcome, {customer.name}")
        print("  1. Browse all books")
        print("  2. Search books")
        print("  3. View my cart")
        print("  4. View my orders")
        print("  5. Logout")
        _separator()
        choice = input("  Choose an option: ").strip()

        if choice == "1":
            browse_catalogue(customer, catalogue, order_manager)
        elif choice == "2":
            search_books(customer, catalogue, order_manager)
        elif choice == "3":
            view_cart(customer, order_manager)
        elif choice == "4":
            view_orders(customer, order_manager)
        elif choice == "5":
            print(f"\n  Goodbye, {customer.name}!\n")
            break
        else:
            print("  Invalid option. Please try again.")


def browse_catalogue(customer: Customer, catalogue: Catalogue, order_manager: OrderManager) -> None:
    """Display all active books and allow selection for details."""
    _header("Book Catalogue")
    books = catalogue.get_all_active()

    if not books:
        print("  No books currently available.")
        input("  Press Enter to go back...")
        return

    for book, stock in books:
        stock_label = f"{stock} in stock" if stock > 0 else "Out of stock"
        print(f"  [{book.id}] {book.title} by {book.author}  — ${book.price:.2f}  ({stock_label})")

    _separator()
    choice = input("  Enter a book ID to view details, or press Enter to go back: ").strip()
    if choice.isdigit():
        view_book_details(int(choice), customer, catalogue, order_manager)


def search_books(customer: Customer, catalogue: Catalogue, order_manager: OrderManager) -> None:
    """Search books by keyword and display results."""
    _header("Search Books")
    keyword = input("  Enter title or author to search: ").strip()
    if not keyword:
        print("  Search term cannot be empty.")
        input("  Press Enter to go back...")
        return

    results = catalogue.search(keyword)
    if not results:
        print(f"  No results found for '{keyword}'.")
        input("  Press Enter to go back...")
        return

    print(f"\n  Results for '{keyword}':\n")
    for book, stock in results:
        stock_label = f"{stock} in stock" if stock > 0 else "Out of stock"
        print(f"  [{book.id}] {book.title} by {book.author}  — ${book.price:.2f}  ({stock_label})")

    _separator()
    choice = input("  Enter a book ID to view details, or press Enter to go back: ").strip()
    if choice.isdigit():
        view_book_details(int(choice), customer, catalogue, order_manager)


def view_book_details(
    book_id: int, customer: Customer, catalogue: Catalogue, order_manager: OrderManager
) -> None:
    """Show full details for a book and allow adding to cart."""
    result = catalogue.get_book_by_id(book_id)
    if result is None:
        print("  Book not found.")
        input("  Press Enter to go back...")
        return

    book, stock = result
    _header("Book Details")
    print(book.display_details())
    stock_label = f"{stock} copies in stock" if stock > 0 else "Currently out of stock"
    print(f"  Stock     : {stock_label}")
    _separator()

    if stock == 0:
        print("  This book is out of stock and cannot be added to your cart.")
        input("  Press Enter to go back...")
        return

    add = input("  Add to cart? (y/n): ").strip().lower()
    if add == "y":
        qty_str = input(f"  How many copies? (available: {stock}): ").strip()
        if not qty_str.isdigit() or int(qty_str) <= 0:
            print("  Invalid quantity. Must be a positive number.")
        else:
            order_manager.add_to_cart(customer.id, book_id, int(qty_str))
    input("  Press Enter to go back...")


def view_cart(customer: Customer, order_manager: OrderManager) -> None:
    """Display cart contents and options to update, remove, or checkout."""
    while True:
        _header("Your Shopping Cart")
        cart = order_manager.get_cart(customer.id)

        if not cart:
            print("  Your cart is empty.")
            input("  Press Enter to go back...")
            return

        for i, (book, qty, subtotal) in enumerate(cart, 1):
            print(f"  {i}. {book.title} x{qty} @ ${book.price:.2f} = ${subtotal:.2f}")

        _separator()
        total = order_manager.cart_total(customer.id)
        print(f"  TOTAL: ${total:.2f}")
        _separator()
        print("  1. Update item quantity")
        print("  2. Remove an item")
        print("  3. Proceed to checkout")
        print("  4. Back")
        _separator()
        choice = input("  Choose: ").strip()

        if choice == "1":
            _update_cart_quantity(customer, cart, order_manager)
        elif choice == "2":
            _remove_cart_item(customer, cart, order_manager)
        elif choice == "3":
            _checkout(customer, order_manager)
            return
        elif choice == "4":
            return
        else:
            print("  Invalid option.")


def _update_cart_quantity(customer, cart, order_manager):
    idx_str = input("  Enter item number to update: ").strip()
    if not idx_str.isdigit() or not (1 <= int(idx_str) <= len(cart)):
        print("  Invalid item number.")
        return
    book, current_qty, _ = cart[int(idx_str) - 1]
    qty_str = input(f"  New quantity for '{book.title}' (current: {current_qty}, 0 to remove): ").strip()
    if not qty_str.isdigit():
        print("  Invalid quantity.")
        return
    order_manager.update_cart_quantity(customer.id, book.id, int(qty_str))


def _remove_cart_item(customer, cart, order_manager):
    idx_str = input("  Enter item number to remove: ").strip()
    if not idx_str.isdigit() or not (1 <= int(idx_str) <= len(cart)):
        print("  Invalid item number.")
        return
    book, _, _ = cart[int(idx_str) - 1]
    order_manager.remove_from_cart(customer.id, book.id)


def _checkout(customer: Customer, order_manager: OrderManager) -> None:
    """Handle the checkout flow — delivery address and payment."""
    _header("Checkout")
    total = order_manager.cart_total(customer.id)
    print(f"  Order total: ${total:.2f}\n")

    address = input(
        f"  Delivery address [{customer.address or 'enter address'}]: "
    ).strip()
    if not address:
        address = customer.address
    if not address:
        print("  Error: A delivery address is required.")
        return

    print("\n  Payment methods: card / paypal / bank")
    payment_type = input("  Choose payment method: ").strip().lower()
    if payment_type not in ("card", "paypal", "bank"):
        print("  Invalid payment method.")
        return

    print()
    order = order_manager.place_order(
        customer.id, customer.name, payment_type, address
    )
    if order:
        print(f"\n  Order #{order.id} placed successfully!")
    input("  Press Enter to continue...")


def view_orders(customer: Customer, order_manager: OrderManager) -> None:
    """Display the customer's order history."""
    _header("My Orders")
    orders = order_manager.get_customer_orders(customer.id)

    if not orders:
        print("  You have no past orders.")
        input("  Press Enter to go back...")
        return

    for order in orders:
        print(order.display())
        _separator()

    input("  Press Enter to go back...")
