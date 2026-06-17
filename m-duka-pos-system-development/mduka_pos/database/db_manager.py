"""
Database Manager - Singleton pattern for SQLite database operations.

Handles table creation, default seeding, and CRUD operations for the
M-Duka POS System.
"""
import sqlite3
import threading
from datetime import datetime
import os

import bcrypt

import config


class DatabaseManager:
    """Thread-safe singleton managing the SQLite database connection."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(DatabaseManager, cls).__new__(cls)
        return cls._instance

    def __init__(self, db_path=None):
        """Initialize the database connection and create tables."""
        if hasattr(self, "_initialized") and self._initialized:
            return
        self.db_path = db_path or config.DB_PATH
        self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._local = threading.local()
        self._initialized = True
        self.initialize_tables()
        self._seed_defaults()

    @property
    def cursor(self):
        """Return a thread-local cursor."""
        if not hasattr(self._local, "cursor") or self._local.cursor is None:
            self._local.cursor = self.connection.cursor()
        return self._local.cursor

    def initialize_tables(self):
        """Create all required tables if they don't exist."""
        try:
            cursor = self.cursor
            # Users table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('admin', 'cashier')),
                    full_name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            # Products table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS products (
                    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL,
                    price REAL NOT NULL CHECK(price > 0),
                    stock_qty INTEGER NOT NULL CHECK(stock_qty >= 0),
                    low_stock_threshold INTEGER DEFAULT 5,
                    barcode TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            # Sales table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS sales (
                    sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cashier_id INTEGER NOT NULL,
                    cashier_name TEXT NOT NULL,
                    total_amount REAL NOT NULL CHECK(total_amount > 0),
                    payment_method TEXT NOT NULL CHECK(payment_method IN ('Cash', 'M-Pesa')),
                    amount_tendered REAL NOT NULL,
                    change_due REAL DEFAULT 0,
                    sale_date TEXT NOT NULL,
                    FOREIGN KEY (cashier_id) REFERENCES users(user_id)
                )
                """
            )
            # Sale items table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS sale_items (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sale_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    product_name TEXT NOT NULL,
                    unit_price REAL NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity > 0),
                    subtotal REAL NOT NULL,
                    FOREIGN KEY (sale_id) REFERENCES sales(sale_id),
                    FOREIGN KEY (product_id) REFERENCES products(product_id)
                )
                """
            )
            self.connection.commit()
        except sqlite3.Error as e:
            self.connection.rollback()
            raise RuntimeError(f"Failed to initialize tables: {e}")

    def _seed_defaults(self):
        """Seed default admin user and sample products if tables are empty."""
        try:
            cursor = self.cursor
            # Check users
            cursor.execute("SELECT COUNT(*) AS cnt FROM users")
            user_count = cursor.fetchone()["cnt"]
            if user_count == 0:
                password_hash = bcrypt.hashpw(
                    config.DEFAULT_ADMIN_PASSWORD.encode("utf-8"),
                    bcrypt.gensalt(),
                ).decode("utf-8")
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute(
                    """
                    INSERT INTO users (username, password_hash, role, full_name, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        config.DEFAULT_ADMIN_USERNAME,
                        password_hash,
                        config.DEFAULT_ADMIN_ROLE,
                        config.DEFAULT_ADMIN_FULLNAME,
                        now,
                    ),
                )

            # Check products
            cursor.execute("SELECT COUNT(*) AS cnt FROM products")
            product_count = cursor.fetchone()["cnt"]
            if product_count == 0:
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                for name, category, price, stock in config.SEED_PRODUCTS:
                    cursor.execute(
                        """
                        INSERT INTO products
                        (name, category, price, stock_qty, low_stock_threshold, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (name, category, price, stock, config.LOW_STOCK_DEFAULT, now),
                    )

            self.connection.commit()
        except sqlite3.Error as e:
            self.connection.rollback()
            raise RuntimeError(f"Failed to seed defaults: {e}")

    def execute_query(self, query: str, params: tuple = ()) -> int:
        """Execute a query and return the last row id."""
        try:
            cursor = self.cursor
            cursor.execute(query, params)
            self.connection.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            self.connection.rollback()
            raise RuntimeError(f"Query execution failed: {e}")

    def fetch_all(self, query: str, params: tuple = ()) -> list:
        """Fetch all matching rows."""
        try:
            cursor = self.cursor
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            raise RuntimeError(f"Fetch all failed: {e}")

    def fetch_one(self, query: str, params: tuple = ()) -> dict | None:
        """Fetch a single row."""
        try:
            cursor = self.cursor
            cursor.execute(query, params)
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            raise RuntimeError(f"Fetch one failed: {e}")

    def insert(self, table: str, data: dict) -> int:
        """Generic insert. Returns last row id."""
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        return self.execute_query(query, tuple(data.values()))

    def update(self, table: str, data: dict, condition: str, params: tuple) -> int:
        """Generic update. Returns last row id."""
        set_clause = ", ".join([f"{k} = ?" for k in data.keys()])
        query = f"UPDATE {table} SET {set_clause} WHERE {condition}"
        return self.execute_query(query, tuple(data.values()) + params)

    def delete(self, table: str, condition: str, params: tuple) -> int:
        """Generic delete. Returns last row id."""
        query = f"DELETE FROM {table} WHERE {condition}"
        return self.execute_query(query, params)

    def close(self):
        """Close the database connection."""
        try:
            if self.connection:
                self.connection.close()
        except sqlite3.Error:
            pass

    def __del__(self):
        """Destructor to ensure connection is closed."""
        try:
            self.close()
        except Exception:
            pass
