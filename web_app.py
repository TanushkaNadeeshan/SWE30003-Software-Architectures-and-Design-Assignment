"""
web_app.py — Flask web front-end for the Favourite Books Online Bookstore.
Reuses all existing models, services, and database layer unchanged.
Run:  python web_app.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from functools import wraps
from flask import Flask, session, redirect, url_for, request, render_template, flash

from db.database import Database
from services.auth_service import AuthService
from services.catalogue import Catalogue
from services.order_manager import OrderManager
from services.notification_service import NotificationService
from models.person import Customer, Administrator

app = Flask(__name__)
app.secret_key = "favouritebooks-web-secret-key"

# ── Bootstrap (mirrors main.py) ────────────────────────────────────────────
_db_path = os.path.join(os.path.dirname(__file__), "bookstore.db")
db = Database()
db.connect(_db_path)

auth_svc = AuthService(db)
catalogue_svc = Catalogue(db)
notifier_svc = NotificationService()
order_mgr = OrderManager(db, catalogue_svc, notifier_svc)


def _seed_books():
    _descriptions = {
        "The Great Gatsby":
            "Set against the glittering backdrop of the Roaring Twenties, The Great Gatsby follows "
            "the enigmatic Jay Gatsby — a self-made millionaire who throws lavish parties in obsessive "
            "pursuit of one dream: to recapture the love of the luminous Daisy Buchanan. Narrated by "
            "the perceptive Nick Carraway, this iconic American novel weaves themes of wealth, obsession, "
            "and the hollow promise of the American Dream into a story as dazzling and ultimately as "
            "tragic as the gilded era it portrays. A masterpiece that has never felt more relevant.",
        "To Kill a Mockingbird":
            "Through the innocent eyes of young Scout Finch growing up in Maycomb, Alabama during the "
            "1930s, Harper Lee's Pulitzer Prize-winning masterpiece lays bare the deep roots of racial "
            "injustice and the quiet courage it takes to stand against it. When Scout's father, the "
            "principled lawyer Atticus Finch, agrees to defend a Black man falsely accused of a terrible "
            "crime, the family faces the full wrath of a divided society. A story of compassion, moral "
            "clarity, and the enduring power of empathy — one of the greatest American novels ever written.",
        "1984":
            "Welcome to Oceania — a totalitarian superstate where Big Brother watches your every move, "
            "the Thought Police punish even unspoken rebellion, and history is rewritten daily to serve "
            "the Party. Winston Smith, a low-ranking Party member, secretly harbours forbidden thoughts "
            "and dares to fall in love — acts of defiance that carry a terrifying price. George Orwell's "
            "chilling and prophetic masterpiece remains the definitive warning about government overreach, "
            "mass surveillance, and the devastating power of propaganda. Written in 1949, it grows more "
            "urgent with every passing year.",
        "Clean Code":
            "Writing code that works is just the beginning. Writing code that others can read, understand, "
            "and confidently build upon — that is a craft. In Clean Code, legendary software engineer "
            "Robert C. 'Uncle Bob' Martin shares decades of hard-won wisdom on what separates "
            "professional-grade software from the kind that becomes tomorrow's unmaintainable nightmare. "
            "Packed with real-world examples, step-by-step refactoring walkthroughs, and battle-tested "
            "principles on naming, functions, and testing, this essential handbook will transform how you "
            "think about your craft and help you take genuine pride in every line you write.",
        "The Pragmatic Programmer":
            "Celebrating 25 years as one of the most influential software books ever published, The "
            "Pragmatic Programmer delivers timeless, career-defining advice that transcends any language "
            "or framework. From personal responsibility and career development to DRY principles, "
            "orthogonality, and the art of estimation, Thomas and Hunt challenge you to think differently "
            "about your craft. Whether you are a seasoned developer or just beginning your journey, this "
            "indispensable guide will inspire you to build better software, ask sharper questions, and "
            "become a more thoughtful, complete professional.",
        "Pride and Prejudice":
            "In the rolling English countryside of Regency-era Britain, the spirited and sharp-tongued "
            "Elizabeth Bennet and the proud, seemingly cold Mr. Darcy seem utterly destined to clash. "
            "But as misunderstandings unravel, hidden depths emerge, and first impressions give way to "
            "something far richer, Jane Austen's most beloved novel blossoms into one of the greatest "
            "love stories ever told. Witty, wise, and endlessly charming, Pride and Prejudice is a "
            "timeless exploration of social class, self-knowledge, and the courage it takes to follow "
            "your heart — as irresistible today as the day it was first published in 1813.",
    }

    existing = db.fetch_one("SELECT COUNT(*) as c FROM books")
    if existing and existing["c"] > 0:
        for title, desc in _descriptions.items():
            db.execute("UPDATE books SET description = ? WHERE title = ?", (desc, title))
        return

    sample = [
        ("The Great Gatsby", "F. Scott Fitzgerald", 19.99, 10,
         "978-0-7432-7356-5", "Fiction", _descriptions["The Great Gatsby"]),
        ("To Kill a Mockingbird", "Harper Lee", 17.99, 8,
         "978-0-06-112008-4", "Fiction", _descriptions["To Kill a Mockingbird"]),
        ("1984", "George Orwell", 15.99, 15,
         "978-0-452-28423-4", "Dystopian Fiction", _descriptions["1984"]),
        ("Clean Code", "Robert C. Martin", 49.99, 5,
         "978-0-13-235088-4", "Technology", _descriptions["Clean Code"]),
        ("The Pragmatic Programmer", "David Thomas & Andrew Hunt", 54.99, 6,
         "978-0-13-595705-9", "Technology", _descriptions["The Pragmatic Programmer"]),
        ("Pride and Prejudice", "Jane Austen", 14.99, 12,
         "978-0-14-143951-8", "Classic Fiction", _descriptions["Pride and Prejudice"]),
    ]
    for title, author, price, qty, isbn, category, description in sample:
        catalogue_svc.add_book(title, author, price, qty, isbn, category, description)


auth_svc.seed_admin("Admin", "admin@favouritebooks.com", "admin123")
_seed_books()


# ── Auth decorators ────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def customer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("user_role") != "customer":
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("user_role") != "admin":
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ── Auth routes ────────────────────────────────────────────────────────────
@app.route("/")
def index():
    role = session.get("user_role")
    if role == "admin":
        return redirect(url_for("admin_books"))
    if role == "customer":
        return redirect(url_for("catalogue"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        user = auth_svc.login(email, password)
        if user is None:
            flash("Invalid email or password.", "error")
            return render_template("login.html")
        session["user_id"] = user.id
        session["user_name"] = user.name
        session["user_role"] = "admin" if isinstance(user, Administrator) else "customer"
        session["user_email"] = user.email
        session["user_address"] = user.address or ""
        return redirect(url_for("index"))
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        address = request.form.get("address", "").strip()
        if not name:
            flash("Name cannot be blank.", "error")
        elif "@" not in email:
            flash("Please enter a valid email.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        else:
            customer = auth_svc.register_customer(name, email, password, address)
            if customer:
                flash("Account created! You can now log in.", "success")
                return redirect(url_for("login"))
            else:
                flash("That email is already registered.", "error")
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ── Customer: Catalogue ────────────────────────────────────────────────────
@app.route("/catalogue")
@customer_required
def catalogue():
    q = request.args.get("q", "").strip()
    books = catalogue_svc.search(q) if q else catalogue_svc.get_all_active()
    return render_template("catalogue.html", books=books, query=q)


@app.route("/book/<int:book_id>")
@customer_required
def book_detail(book_id):
    result = catalogue_svc.get_book_by_id(book_id)
    if result is None or not result[0].is_active:
        flash("Book not found.", "error")
        return redirect(url_for("catalogue"))
    book, stock = result
    return render_template("book.html", book=book, stock=stock)


# ── Customer: Cart ─────────────────────────────────────────────────────────
@app.route("/cart/add", methods=["POST"])
@customer_required
def cart_add():
    book_id = int(request.form.get("book_id", 0))
    try:
        quantity = int(request.form.get("quantity", 1))
    except ValueError:
        quantity = 1
    ok = order_mgr.add_to_cart(session["user_id"], book_id, quantity)
    if ok:
        flash("Added to cart.", "success")
    else:
        flash("Could not add to cart — check stock availability.", "error")
    return redirect(url_for("book_detail", book_id=book_id))


@app.route("/cart")
@customer_required
def cart():
    items = order_mgr.get_cart(session["user_id"])
    total = sum(s for _, _, s in items)
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/update", methods=["POST"])
@customer_required
def cart_update():
    book_id = int(request.form.get("book_id", 0))
    try:
        quantity = int(request.form.get("quantity", 1))
    except ValueError:
        quantity = 1
    order_mgr.update_cart_quantity(session["user_id"], book_id, quantity)
    return redirect(url_for("cart"))


@app.route("/cart/remove", methods=["POST"])
@customer_required
def cart_remove():
    book_id = int(request.form.get("book_id", 0))
    order_mgr.remove_from_cart(session["user_id"], book_id)
    return redirect(url_for("cart"))


# ── Customer: Checkout & Orders ────────────────────────────────────────────
@app.route("/checkout", methods=["GET", "POST"])
@customer_required
def checkout():
    items = order_mgr.get_cart(session["user_id"])
    total = sum(s for _, _, s in items)
    if not items:
        flash("Your cart is empty.", "error")
        return redirect(url_for("cart"))
    if request.method == "POST":
        address = request.form.get("address", "").strip() or session.get("user_address", "")
        payment_type = request.form.get("payment_type", "card")
        if not address:
            flash("Delivery address is required.", "error")
        else:
            order = order_mgr.place_order(
                session["user_id"], session["user_name"], payment_type, address
            )
            if order:
                flash(f"Order #{order.id} placed successfully! Payment received.", "success")
                return redirect(url_for("orders"))
            else:
                flash("Order could not be placed. Please try again.", "error")
    return render_template("checkout.html", items=items, total=total,
                           default_address=session.get("user_address", ""))


@app.route("/orders")
@customer_required
def orders():
    order_list = order_mgr.get_customer_orders(session["user_id"])
    return render_template("orders.html", orders=order_list)


# ── Admin: Books ───────────────────────────────────────────────────────────
@app.route("/admin/books")
@admin_required
def admin_books():
    books = catalogue_svc.get_all_books_admin()
    return render_template("admin_books.html", books=books)


@app.route("/admin/books/add", methods=["GET", "POST"])
@admin_required
def admin_add_book():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        isbn = request.form.get("isbn", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        try:
            price = float(request.form.get("price", 0))
            quantity = int(request.form.get("quantity", 0))
        except ValueError:
            flash("Price and quantity must be numbers.", "error")
            return render_template("admin_add_book.html")
        book = catalogue_svc.add_book(title, author, price, quantity, isbn, category, description)
        if book:
            flash(f"Book '{book.title}' added.", "success")
            return redirect(url_for("admin_books"))
        else:
            flash("Failed to add book. Check all required fields.", "error")
    return render_template("admin_add_book.html")


@app.route("/admin/books/<int:book_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit_book(book_id):
    result = catalogue_svc.get_book_by_id(book_id)
    if result is None:
        flash("Book not found.", "error")
        return redirect(url_for("admin_books"))
    book, stock = result
    if request.method == "POST":
        title = request.form.get("title", "").strip() or book.title
        author = request.form.get("author", "").strip() or book.author
        isbn = request.form.get("isbn", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        try:
            price = float(request.form.get("price", book.price))
        except ValueError:
            flash("Price must be a number.", "error")
            return render_template("admin_edit_book.html", book=book, stock=stock)
        ok = catalogue_svc.update_book(
            book_id, title=title, author=author, price=price,
            isbn=isbn, category=category, description=description
        )
        if ok:
            flash("Book updated.", "success")
            return redirect(url_for("admin_books"))
        else:
            flash("Update failed.", "error")
    return render_template("admin_edit_book.html", book=book, stock=stock)


@app.route("/admin/books/<int:book_id>/deactivate", methods=["POST"])
@admin_required
def admin_deactivate_book(book_id):
    catalogue_svc.deactivate_book(book_id)
    flash("Book deactivated.", "success")
    return redirect(url_for("admin_books"))


@app.route("/admin/books/<int:book_id>/stock", methods=["POST"])
@admin_required
def admin_update_stock(book_id):
    try:
        quantity = int(request.form.get("quantity", 0))
    except ValueError:
        flash("Quantity must be a whole number.", "error")
        return redirect(url_for("admin_books"))
    catalogue_svc.update_stock(book_id, quantity)
    flash("Stock updated.", "success")
    return redirect(url_for("admin_books"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
