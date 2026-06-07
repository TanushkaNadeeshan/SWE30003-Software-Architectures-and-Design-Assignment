"""
OrderManager service for the Online Bookstore System.

Coordinates the full order workflow: managing the shopping cart,
reserving stock, processing payment, creating the Order and Invoice,
and triggering notifications.
"""

from typing import Dict, List, Optional, Tuple

from db.database import Database
from models.book import Book
from models.order import Order, OrderItem
from models.invoice import Invoice
from models.payment import Payment, PaymentFactory
from services.catalogue import Catalogue
from services.notification_service import NotificationService


class OrderManager:
    """
    Orchestrates the checkout workflow.
    Keeps cart state, coordinates stock reservation,
    payment processing, order and invoice creation.
    """

    def __init__(
        self,
        db: Database,
        catalogue: Catalogue,
        notifier: NotificationService,
    ):
        self._db = db
        self._catalogue = catalogue
        self._notifier = notifier

    # ------------------------------------------------------------------
    # Shopping cart
    # ------------------------------------------------------------------

    def get_cart(self, customer_id: int) -> List[Tuple[Book, int, float]]:
        """
        Return the current cart as a list of (Book, quantity, subtotal) tuples.
        """
        rows = self._db.fetch_all(
            """
            SELECT ci.book_id, ci.quantity, b.title, b.author, b.price,
                   b.is_active, b.isbn, b.category, b.description
            FROM cart_items ci
            JOIN books b ON b.id = ci.book_id
            WHERE ci.customer_id = ?
            """,
            (customer_id,),
        )
        result = []
        for r in rows:
            book = Book(
                r["book_id"], r["title"], r["author"], r["price"],
                r["isbn"] or "", r["category"] or "", r["description"] or "",
                bool(r["is_active"]),
            )
            qty = r["quantity"]
            result.append((book, qty, book.price * qty))
        return result

    def add_to_cart(self, customer_id: int, book_id: int, quantity: int) -> bool:
        """
        Add or update a book in the customer's cart.
        Validates stock availability before adding.
        Returns True on success.
        """
        if quantity <= 0:
            print("  Error: Quantity must be at least 1.")
            return False

        result = self._catalogue.get_book_by_id(book_id)
        if result is None:
            print("  Error: Book not found.")
            return False

        book, stock = result
        if not book.is_active:
            print("  Error: This book is no longer available.")
            return False

        # Check existing cart quantity
        existing = self._db.fetch_one(
            "SELECT quantity FROM cart_items WHERE customer_id = ? AND book_id = ?",
            (customer_id, book_id),
        )
        current_qty = existing["quantity"] if existing else 0
        total_qty = current_qty + quantity

        if stock < total_qty:
            print(f"  Error: Only {stock} copies available (you already have {current_qty} in cart).")
            return False

        if existing:
            self._db.execute(
                "UPDATE cart_items SET quantity = ? WHERE customer_id = ? AND book_id = ?",
                (total_qty, customer_id, book_id),
            )
        else:
            self._db.execute(
                "INSERT INTO cart_items (customer_id, book_id, quantity) VALUES (?, ?, ?)",
                (customer_id, book_id, quantity),
            )
        print(f"  Added {quantity}x '{book.title}' to cart.")
        return True

    def update_cart_quantity(
        self, customer_id: int, book_id: int, quantity: int
    ) -> bool:
        """
        Set the quantity of an item already in the cart.
        If quantity is 0, the item is removed.
        """
        if quantity < 0:
            print("  Error: Quantity cannot be negative.")
            return False

        if quantity == 0:
            return self.remove_from_cart(customer_id, book_id)

        result = self._catalogue.get_book_by_id(book_id)
        if result is None:
            print("  Error: Book not found.")
            return False
        _, stock = result

        if stock < quantity:
            print(f"  Error: Only {stock} copies available.")
            return False

        self._db.execute(
            "UPDATE cart_items SET quantity = ? WHERE customer_id = ? AND book_id = ?",
            (quantity, customer_id, book_id),
        )
        print(f"  Cart updated.")
        return True

    def remove_from_cart(self, customer_id: int, book_id: int) -> bool:
        """Remove a book from the cart entirely."""
        self._db.execute(
            "DELETE FROM cart_items WHERE customer_id = ? AND book_id = ?",
            (customer_id, book_id),
        )
        print("  Item removed from cart.")
        return True

    def clear_cart(self, customer_id: int) -> None:
        """Empty the cart after a successful order."""
        self._db.execute(
            "DELETE FROM cart_items WHERE customer_id = ?", (customer_id,)
        )

    def cart_total(self, customer_id: int) -> float:
        """Return the current cart total."""
        items = self.get_cart(customer_id)
        return sum(subtotal for _, _, subtotal in items)

    # ------------------------------------------------------------------
    # Order placement
    # ------------------------------------------------------------------

    def place_order(
        self,
        customer_id: int,
        customer_name: str,
        payment_type: str,
        delivery_address: str,
    ) -> Optional[Order]:
        """
        Place an order for everything currently in the customer's cart.

        Steps:
          1. Validate cart is not empty and stock is sufficient.
          2. Reserve stock.
          3. Create Order record.
          4. Process payment (simulated).
          5. Update order status to 'paid'.
          6. Generate Invoice.
          7. Notify customer.
          8. Clear cart.

        Returns the completed Order, or None if placement fails.
        """
        cart = self.get_cart(customer_id)
        if not cart:
            print("  Error: Your cart is empty.")
            return None

        # Validate stock for all items before touching anything
        for book, qty, _ in cart:
            inv = self._catalogue.get_inventory(book.id)
            if inv is None or not inv.is_available(qty):
                stock = inv.quantity if inv else 0
                print(
                    f"  Error: Not enough stock for '{book.title}'. "
                    f"Available: {stock}, requested: {qty}."
                )
                return None

        # Calculate total
        total = sum(subtotal for _, _, subtotal in cart)

        # Reserve stock
        for book, qty, _ in cart:
            self._db.execute(
                "UPDATE inventory SET quantity = quantity - ? WHERE book_id = ?",
                (qty, book.id),
            )

        # Create Order in DB
        cursor = self._db.execute(
            "INSERT INTO orders (customer_id, total, status) VALUES (?, ?, 'pending')",
            (customer_id, total),
        )
        order_id = cursor.lastrowid

        # Insert OrderItems
        items = []
        for book, qty, _ in cart:
            item_cursor = self._db.execute(
                "INSERT INTO order_items (order_id, book_id, title, quantity, unit_price) "
                "VALUES (?, ?, ?, ?, ?)",
                (order_id, book.id, book.title, qty, book.price),
            )
            items.append(
                OrderItem(item_cursor.lastrowid, order_id, book.id, book.title, qty, book.price)
            )

        # Process payment
        print(f"\n  --- Payment ---")
        payment: Payment = PaymentFactory.create(payment_type, total)
        success = payment.process()

        if not success:
            # Rollback stock reservation
            for book, qty, _ in cart:
                self._db.execute(
                    "UPDATE inventory SET quantity = quantity + ? WHERE book_id = ?",
                    (qty, book.id),
                )
            self._db.execute(
                "UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,)
            )
            print("  Payment failed. Order cancelled.")
            return None

        # Mark order paid
        self._db.execute(
            "UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,)
        )

        # Generate invoice
        inv_cursor = self._db.execute(
            "INSERT INTO invoices (order_id, customer_id, total) VALUES (?, ?, ?)",
            (order_id, customer_id, total),
        )
        invoice = Invoice(inv_cursor.lastrowid, order_id, customer_id, total)
        print(invoice.display())

        # Notify customer
        self._notifier.order_confirmed(customer_name, order_id)
        self._notifier.payment_received(customer_name, order_id, total)
        self._notifier.invoice_ready(customer_name, invoice.id)

        # Clear cart
        self.clear_cart(customer_id)

        return Order(order_id, customer_id, total, "paid", items=items)

    def get_customer_orders(self, customer_id: int) -> List[Order]:
        """Return all past orders for a customer."""
        order_rows = self._db.fetch_all(
            "SELECT * FROM orders WHERE customer_id = ? ORDER BY created_at DESC",
            (customer_id,),
        )
        orders = []
        for o in order_rows:
            item_rows = self._db.fetch_all(
                "SELECT * FROM order_items WHERE order_id = ?", (o["id"],)
            )
            items = [
                OrderItem(i["id"], i["order_id"], i["book_id"], i["title"],
                          i["quantity"], i["unit_price"])
                for i in item_rows
            ]
            orders.append(Order(o["id"], o["customer_id"], o["total"], o["status"],
                                o["created_at"], items))
        return orders
