"""AgriConnect Rwanda produce marketplace."""

from __future__ import annotations

import hmac
import os
import re
import secrets
import socket
import sqlite3
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


SEED_PRODUCE = [
    {
        "id": "PRD-001",
        "name": "Irish potatoes",
        "cooperative": "Musanze Farmers Cooperative",
        "unit": "kg",
        "price_rwf": 450,
        "stock": 1200,
    },
    {
        "id": "PRD-002",
        "name": "Fresh beans",
        "cooperative": "Huye Growers Cooperative",
        "unit": "kg",
        "price_rwf": 800,
        "stock": 700,
    },
    {
        "id": "PRD-003",
        "name": "Avocados",
        "cooperative": "Rulindo Harvest Cooperative",
        "unit": "crate",
        "price_rwf": 6500,
        "stock": 85,
    },
    {
        "id": "PRD-004",
        "name": "Sweet potatoes",
        "cooperative": "Aline's Farm",
        "unit": "kg",
        "price_rwf": 350,
        "stock": 540,
    },
    {
        "id": "PRD-005",
        "name": "Fresh maize",
        "cooperative": "Nyagatare Grain Growers",
        "unit": "kg",
        "price_rwf": 400,
        "stock": 860,
    },
    {
        "id": "PRD-006",
        "name": "Cassava",
        "cooperative": "Rusizi Valley Cooperative",
        "unit": "kg",
        "price_rwf": 300,
        "stock": 620,
    },
    {
        "id": "PRD-007",
        "name": "Green plantains",
        "cooperative": "Nyamasheke Banana Farmers",
        "unit": "bunch",
        "price_rwf": 2500,
        "stock": 95,
    },
    {
        "id": "PRD-008",
        "name": "Tomatoes",
        "cooperative": "Kigali Fresh Growers",
        "unit": "kg",
        "price_rwf": 900,
        "stock": 330,
    },
    {
        "id": "PRD-009",
        "name": "Red onions",
        "cooperative": "Bugesera Market Gardeners",
        "unit": "kg",
        "price_rwf": 1100,
        "stock": 270,
    },
    {
        "id": "PRD-010",
        "name": "Cabbage",
        "cooperative": "Musanze Hills Cooperative",
        "unit": "piece",
        "price_rwf": 700,
        "stock": 210,
    },
    {
        "id": "PRD-011",
        "name": "Carrots",
        "cooperative": "Huye Growers Cooperative",
        "unit": "kg",
        "price_rwf": 1000,
        "stock": 180,
    },
    {
        "id": "PRD-012",
        "name": "Pineapples",
        "cooperative": "Kirehe Sunshine Farms",
        "unit": "piece",
        "price_rwf": 1800,
        "stock": 140,
    },
    {
        "id": "PRD-013",
        "name": "Yellow bananas",
        "cooperative": "Nyamasheke Banana Farmers",
        "unit": "bunch",
        "price_rwf": 2200,
        "stock": 75,
    },
    {
        "id": "PRD-014",
        "name": "Passion fruit",
        "cooperative": "Rulindo Harvest Cooperative",
        "unit": "kg",
        "price_rwf": 1600,
        "stock": 125,
    },
    {
        "id": "PRD-015",
        "name": "Hot chili peppers",
        "cooperative": "Gisagara Spices Cooperative",
        "unit": "kg",
        "price_rwf": 2400,
        "stock": 90,
    },
    {
        "id": "PRD-016",
        "name": "Groundnuts",
        "cooperative": "Gatsibo Nut Growers",
        "unit": "kg",
        "price_rwf": 1700,
        "stock": 190,
    },
    {
        "id": "PRD-017",
        "name": "Sorghum",
        "cooperative": "Nyagatare Grain Growers",
        "unit": "kg",
        "price_rwf": 650,
        "stock": 420,
    },
    {
        "id": "PRD-018",
        "name": "Green peas",
        "cooperative": "Musanze Hills Cooperative",
        "unit": "kg",
        "price_rwf": 1300,
        "stock": 155,
    },
    {
        "id": "PRD-019",
        "name": "Eggplants",
        "cooperative": "Bugesera Market Gardeners",
        "unit": "kg",
        "price_rwf": 850,
        "stock": 145,
    },
    {
        "id": "PRD-020",
        "name": "Green bell peppers",
        "cooperative": "Kigali Fresh Growers",
        "unit": "kg",
        "price_rwf": 1200,
        "stock": 115,
    },
]
ROLES = {"buyer", "farmer"}
UNITS = {"kg", "crate", "bunch", "box", "piece"}
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PRODUCT_EMOJIS = {
    "PRD-001": "🥔",
    "PRD-002": "🫘",
    "PRD-003": "🥑",
    "PRD-004": "🍠",
    "PRD-005": "🌽",
    "PRD-006": "🌿",
    "PRD-007": "🍌",
    "PRD-008": "🍅",
    "PRD-009": "🧅",
    "PRD-010": "🥬",
    "PRD-011": "🥕",
    "PRD-012": "🍍",
    "PRD-013": "🍌",
    "PRD-014": "🟣",
    "PRD-015": "🌶️",
    "PRD-016": "🥜",
    "PRD-017": "🌾",
    "PRD-018": "🫛",
    "PRD-019": "🍆",
    "PRD-020": "🫑",
}


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        AGRI_API_KEY=os.environ.get("AGRI_API_KEY", ""),
        APP_ENV=os.environ.get("APP_ENV", "development"),
        DATABASE=os.environ.get(
            "AGRI_DATABASE_PATH", str(Path(app.instance_path) / "agriconnect.sqlite3")
        ),
        SECRET_KEY=os.environ.get("AGRI_SESSION_SECRET", ""),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("AGRI_SECURE_COOKIE", "").lower() == "true",
        INSTANCE_ID=os.environ.get("POD_NAME") or socket.gethostname(),
        NODE_NAME=os.environ.get("NODE_NAME", "local"),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["AGRI_API_KEY"]:
        raise RuntimeError("AGRI_API_KEY must be configured; refusing to start without it")
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("AGRI_SESSION_SECRET must be configured; refusing to start without it")

    database_path = app.config["DATABASE"]
    if database_path != ":memory:":
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)

    def connect_db() -> sqlite3.Connection:
        connection = sqlite3.connect(database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    def initialize_db() -> None:
        db = connect_db()
        try:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('buyer', 'farmer')),
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS products (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    cooperative TEXT NOT NULL,
                    unit TEXT NOT NULL,
                    price_rwf INTEGER NOT NULL CHECK (price_rwf > 0),
                    stock INTEGER NOT NULL CHECK (stock >= 0),
                    seller_id INTEGER REFERENCES users(id) ON DELETE SET NULL
                );
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    public_id TEXT NOT NULL UNIQUE,
                    product_id TEXT NOT NULL,
                    buyer_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    quantity INTEGER NOT NULL CHECK (quantity > 0),
                    unit TEXT NOT NULL,
                    total_rwf INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_orders_buyer ON orders(buyer_id, id DESC);
                CREATE INDEX IF NOT EXISTS idx_products_seller ON products(seller_id);
                """
            )
            db.executemany(
                """
                INSERT OR IGNORE INTO products
                    (id, name, cooperative, unit, price_rwf, stock)
                VALUES (:id, :name, :cooperative, :unit, :price_rwf, :stock)
                """,
                SEED_PRODUCE,
            )
            db.commit()
        finally:
            db.close()

    initialize_db()

    def get_db() -> sqlite3.Connection:
        if "db" not in g:
            g.db = connect_db()
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def csrf_token() -> str:
        token = session.get("_csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["_csrf_token"] = token
        return token

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def load_user() -> None:
        user_id = session.get("user_id")
        g.user = get_db().execute(
            "SELECT id, name, email, role FROM users WHERE id = ?", (user_id,)
        ).fetchone() if user_id else None

    @app.after_request
    def security_headers(response):
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; img-src 'self' data:; "
            "form-action 'self'; base-uri 'self'; frame-ancestors 'none'",
        )
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        private_endpoints = {
            "account",
            "farmer_inventory",
            "farmer_product_new",
            "farmer_product_update",
            "logout",
            "settings",
            "update_password",
            "update_profile",
            "web_create_order",
        }
        if g.get("user") is not None or request.endpoint in private_endpoints:
            response.headers["Cache-Control"] = "private, no-store, no-cache, max-age=0, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            response.vary.add("Cookie")
        return response

    def validate_csrf() -> bool:
        submitted = request.form.get("_csrf_token", "")
        expected = session.get("_csrf_token", "")
        if not submitted or not expected or not hmac.compare_digest(submitted, expected):
            flash("Your form expired. Please try again.", "error")
            return False
        return True

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash("Please sign in to continue.", "info")
                return redirect(url_for("login"))
            return view(*args, **kwargs)

        return wrapped

    def farmer_required(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if g.user["role"] != "farmer":
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    def api_key_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            provided = request.headers.get("X-API-Key", "")
            if not hmac.compare_digest(provided, app.config["AGRI_API_KEY"]):
                return jsonify(error="unauthorized", message="A valid X-API-Key is required"), 401
            return view(*args, **kwargs)

        return wrapped

    def place_order(product_id: str, quantity: int, buyer_id: int | None):
        db = get_db()
        db.execute("BEGIN IMMEDIATE")
        product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if product is None:
            db.rollback()
            return None, ("not_found", None)
        if quantity > product["stock"]:
            available = product["stock"]
            db.rollback()
            return None, ("insufficient_stock", available)

        cursor = db.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
            (quantity, product_id, quantity),
        )
        if cursor.rowcount != 1:
            db.rollback()
            return None, ("insufficient_stock", 0)

        created_at = datetime.now(timezone.utc).isoformat()
        order_id = db.execute(
            """
            INSERT INTO orders
                (public_id, product_id, buyer_id, quantity, unit, total_rwf, status, created_at)
            VALUES ('pending', ?, ?, ?, ?, ?, 'confirmed', ?)
            """,
            (product_id, buyer_id, quantity, product["unit"], quantity * product["price_rwf"], created_at),
        ).lastrowid
        public_id = f"ORD-{order_id:04d}"
        db.execute("UPDATE orders SET public_id = ? WHERE id = ?", (public_id, order_id))
        db.commit()
        return {
            "id": public_id,
            "product_id": product_id,
            "quantity": quantity,
            "unit": product["unit"],
            "total_rwf": quantity * product["price_rwf"],
            "status": "confirmed",
            "created_at": created_at,
        }, None

    @app.get("/")
    def home():
        search = request.args.get("q", "").strip()[:80]
        query = """
            SELECT products.*, users.name AS seller_name
            FROM products LEFT JOIN users ON users.id = products.seller_id
            WHERE stock > 0
        """
        params: list[object] = []
        if search:
            query += " AND (products.name LIKE ? OR products.cooperative LIKE ?)"
            escaped_search = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = "%" + escaped_search + "%"
            query = query.replace("products.name LIKE ?", "products.name LIKE ? ESCAPE '\\'")
            query = query.replace(
                "products.cooperative LIKE ?",
                "products.cooperative LIKE ? ESCAPE '\\'",
            )
            params.extend((pattern, pattern))
        query += " ORDER BY seller_id IS NOT NULL, name COLLATE NOCASE"
        products = [
            {**dict(product), "emoji": PRODUCT_EMOJIS.get(product["id"], "🌱")}
            for product in get_db().execute(query, params).fetchall()
        ]
        return render_template("index.html", products=products, search=search)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("home"))
        if request.method == "POST":
            if not validate_csrf():
                return redirect(url_for("register"))
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirmation = request.form.get("confirm_password", "")
            role = request.form.get("role", "")
            errors = []
            if not name or len(name) > 100:
                errors.append("Enter a name between 1 and 100 characters.")
            if not email or len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
                errors.append("Enter a valid email address.")
            if len(password) < 10 or len(password) > 128:
                errors.append("Your password must be between 10 and 128 characters.")
            if password != confirmation:
                errors.append("The passwords do not match.")
            if role not in ROLES:
                errors.append("Choose a buyer or farmer account.")
            if errors:
                for error in errors:
                    flash(error, "error")
                return render_template("register.html"), 400
            try:
                db = get_db()
                db.execute(
                    """
                    INSERT INTO users (name, email, password_hash, role, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        name,
                        email,
                        generate_password_hash(password),
                        role,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                db.commit()
            except sqlite3.IntegrityError:
                flash("An account with that email already exists. Please sign in.", "error")
                return render_template("register.html"), 409
            flash("Your account is ready. Please sign in.", "success")
            return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("home"))
        if request.method == "POST":
            if not validate_csrf():
                return redirect(url_for("login"))
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = get_db().execute(
                "SELECT id, password_hash FROM users WHERE email = ?", (email,)
            ).fetchone()
            if user is None or not check_password_hash(user["password_hash"], password):
                flash("Email or password is incorrect.", "error")
                return render_template("login.html"), 401
            session.clear()
            session["user_id"] = user["id"]
            session.permanent = True
            flash("Welcome back.", "success")
            return redirect(url_for("home"))
        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        if not validate_csrf():
            return redirect(url_for("home"))
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("home"))

    @app.post("/orders")
    @login_required
    def web_create_order():
        if not validate_csrf():
            return redirect(url_for("home"))
        product_id = request.form.get("product_id", "")
        try:
            quantity = int(request.form.get("quantity", ""))
        except ValueError:
            quantity = 0
        if not product_id or quantity <= 0 or quantity > 1_000_000:
            flash("Enter a valid quantity.", "error")
            return redirect(url_for("home"))
        order, error = place_order(product_id, quantity, g.user["id"])
        if error:
            if error[0] == "not_found":
                flash("That produce listing is no longer available.", "error")
            else:
                flash(f"Only {error[1]} units are currently available.", "error")
            return redirect(url_for("home"))
        flash(f"Order {order['id']} confirmed.", "success")
        return redirect(url_for("account"))

    @app.get("/account")
    @login_required
    def account():
        orders = get_db().execute(
            """
            SELECT orders.*, products.name AS product_name, products.cooperative
            FROM orders JOIN products ON products.id = orders.product_id
            WHERE buyer_id = ? ORDER BY orders.id DESC
            """,
            (g.user["id"],),
        ).fetchall()
        return render_template("account.html", orders=orders)

    @app.get("/settings")
    @login_required
    def settings():
        return render_template("settings.html")

    @app.post("/settings/profile")
    @login_required
    def update_profile():
        if not validate_csrf():
            return redirect(url_for("settings"))
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        current_password = request.form.get("current_password", "")
        password_row = get_db().execute(
            "SELECT password_hash FROM users WHERE id = ?", (g.user["id"],)
        ).fetchone()
        if not check_password_hash(password_row["password_hash"], current_password):
            flash("Your current password is incorrect.", "error")
            return redirect(url_for("settings"))
        if not name or len(name) > 100 or not email or len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
            flash("Enter a valid name and email address.", "error")
            return redirect(url_for("settings"))
        try:
            db = get_db()
            db.execute(
                "UPDATE users SET name = ?, email = ? WHERE id = ?",
                (name, email, g.user["id"]),
            )
            db.commit()
        except sqlite3.IntegrityError:
            get_db().rollback()
            flash("That email address is already in use.", "error")
            return redirect(url_for("settings"))
        flash("Your profile has been updated.", "success")
        return redirect(url_for("settings"))

    @app.post("/settings/password")
    @login_required
    def update_password():
        if not validate_csrf():
            return redirect(url_for("settings"))
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirmation = request.form.get("confirm_password", "")
        password_row = get_db().execute(
            "SELECT password_hash FROM users WHERE id = ?", (g.user["id"],)
        ).fetchone()
        if not check_password_hash(password_row["password_hash"], current_password):
            flash("Your current password is incorrect.", "error")
            return redirect(url_for("settings"))
        if len(new_password) < 10 or len(new_password) > 128:
            flash("Your new password must be between 10 and 128 characters.", "error")
            return redirect(url_for("settings"))
        if new_password != confirmation:
            flash("The new passwords do not match.", "error")
            return redirect(url_for("settings"))
        if check_password_hash(password_row["password_hash"], new_password):
            flash("Choose a password different from your current one.", "error")
            return redirect(url_for("settings"))
        db = get_db()
        db.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (generate_password_hash(new_password), g.user["id"]),
        )
        db.commit()
        session.clear()
        session["user_id"] = g.user["id"]
        session.permanent = True
        session["_csrf_token"] = secrets.token_urlsafe(32)
        flash("Your password has been changed.", "success")
        return redirect(url_for("settings"))

    @app.get("/farmer/inventory")
    @farmer_required
    def farmer_inventory():
        products = get_db().execute(
            "SELECT * FROM products WHERE seller_id = ? ORDER BY name COLLATE NOCASE",
            (g.user["id"],),
        ).fetchall()
        return render_template("inventory.html", products=products)

    @app.route("/farmer/products/new", methods=["GET", "POST"])
    @farmer_required
    def farmer_product_new():
        if request.method == "POST":
            if not validate_csrf():
                return redirect(url_for("farmer_product_new"))
            name = request.form.get("name", "").strip()
            unit = request.form.get("unit", "")
            cooperative = request.form.get("cooperative", "").strip() or g.user["name"]
            try:
                price = int(request.form.get("price_rwf", ""))
                stock = int(request.form.get("stock", ""))
            except ValueError:
                price, stock = 0, -1
            if (
                not name or len(name) > 100 or not cooperative or len(cooperative) > 120
                or unit not in UNITS or price <= 0 or price > 100_000_000
                or stock < 0 or stock > 1_000_000_000
            ):
                flash("Check the listing details and enter valid values.", "error")
                return render_template("product_new.html"), 400
            product_id = f"USR-{secrets.token_hex(4).upper()}"
            db = get_db()
            db.execute(
                """
                INSERT INTO products
                    (id, name, cooperative, unit, price_rwf, stock, seller_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (product_id, name, cooperative, unit, price, stock, g.user["id"]),
            )
            db.commit()
            flash("Your produce listing is live.", "success")
            return redirect(url_for("farmer_inventory"))
        return render_template("product_new.html")

    @app.post("/farmer/products/<product_id>")
    @farmer_required
    def farmer_product_update(product_id: str):
        if not validate_csrf():
            return redirect(url_for("farmer_inventory"))
        try:
            price = int(request.form.get("price_rwf", ""))
            stock = int(request.form.get("stock", ""))
        except ValueError:
            price, stock = 0, -1
        if price <= 0 or price > 100_000_000 or stock < 0 or stock > 1_000_000_000:
            flash("Enter a valid price and stock quantity.", "error")
            return redirect(url_for("farmer_inventory"))
        cursor = get_db().execute(
            """
            UPDATE products SET price_rwf = ?, stock = ?
            WHERE id = ? AND seller_id = ?
            """,
            (price, stock, product_id, g.user["id"]),
        )
        if cursor.rowcount == 0:
            abort(404)
        get_db().commit()
        flash("Your listing has been updated.", "success")
        return redirect(url_for("farmer_inventory"))

    @app.get("/health")
    def health():
        get_db().execute("SELECT 1")
        return jsonify(status="healthy", service="agriconnect-api"), 200

    @app.get("/api/produce")
    def list_produce():
        cooperative = request.args.get("cooperative", "").strip()
        query = "SELECT * FROM products"
        params: tuple[object, ...] = ()
        if cooperative:
            query += " WHERE cooperative LIKE ?"
            params = (f"%{cooperative}%",)
        items = [
            {
                key: row[key]
                for key in ("id", "name", "cooperative", "unit", "price_rwf", "stock")
            }
            for row in get_db().execute(query, params).fetchall()
        ]
        return jsonify(items=items, count=len(items)), 200

    @app.get("/api/produce/<produce_id>")
    def get_produce(produce_id: str):
        item = get_db().execute("SELECT * FROM products WHERE id = ?", (produce_id,)).fetchone()
        if item is None:
            return jsonify(error="not_found", message="Produce item was not found"), 404
        return jsonify(dict(item)), 200

    @app.post("/api/orders")
    @api_key_required
    def create_order():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="invalid_request", message="A JSON object is required"), 400
        product_id = payload.get("product_id")
        quantity = payload.get("quantity")
        if (
            not isinstance(product_id, str)
            or not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity <= 0
        ):
            return jsonify(
                error="invalid_request",
                message="product_id must be a string and quantity must be a positive integer",
            ), 400
        order, error = place_order(product_id, quantity, None)
        if error:
            if error[0] == "not_found":
                return jsonify(error="not_found", message="Produce item was not found"), 404
            return jsonify(
                error="insufficient_stock",
                available=error[1],
                requested=quantity,
            ), 409
        return jsonify(order=order), 201

    @app.get("/api/orders")
    @api_key_required
    def list_orders():
        rows = get_db().execute("SELECT * FROM orders ORDER BY id").fetchall()
        orders = [
            {
                "id": row["public_id"],
                "product_id": row["product_id"],
                "quantity": row["quantity"],
                "unit": row["unit"],
                "total_rwf": row["total_rwf"],
                "status": row["status"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]
        return jsonify(orders=orders, count=len(orders)), 200

    @app.get("/api/info")
    def info():
        return jsonify(
            service="agriconnect-api",
            environment=app.config["APP_ENV"],
            instance=app.config["INSTANCE_ID"],
            node=app.config["NODE_NAME"],
        ), 200

    return app


app = create_app()
