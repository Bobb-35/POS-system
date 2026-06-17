"""
M-Duka POS System - Application Configuration
"""
import os

SHOP_NAME = "M-Duka Shop"
SHOP_LOCATION = "Nairobi, Kenya"
DB_PATH = "mduka_pos.db"
LOW_STOCK_DEFAULT = 5
CURRENCY = "KES"
MAX_LOGIN_ATTEMPTS = 3
EXPORT_DIR = "exports"
RECEIPTS_DIR = "exports/receipts"
APP_TITLE = "M-Duka POS System"
APP_VERSION = "1.0.0"

PRODUCT_CATEGORIES = [
    "Flour/Unga",
    "Cooking Oil",
    "Beverages",
    "Dairy",
    "Stationery",
    "Electronics",
    "Snacks",
    "Household",
    "Personal Care",
    "Other",
]

# Window size constants
LOGIN_WINDOW_SIZE = "420x360"
ADMIN_WINDOW_SIZE = "1100x700"
CASHIER_WINDOW_SIZE = "1100x700"
PRODUCT_FORM_SIZE = "450x500"
RECEIPT_DIALOG_SIZE = "420x550"

# Theme colors
THEME_PRIMARY = "#1a6b3a"
THEME_ACCENT = "#cc0000"
THEME_BG = "#f5f5f5"
THEME_ROW_ALT = "#e8f5e9"
THEME_WHITE = "#ffffff"
THEME_ORANGE = "#ff8c00"
THEME_GREEN = "#2e7d32"
THEME_RED = "#c62828"

# Default admin credentials
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"
DEFAULT_ADMIN_FULLNAME = "System Administrator"
DEFAULT_ADMIN_ROLE = "admin"

# Seed products
SEED_PRODUCTS = [
    ("Pembe Unga 2kg", "Flour/Unga", 180.00, 50),
    ("Salit Cooking Oil 2L", "Cooking Oil", 420.00, 30),
    ("Brookside Milk 500ml", "Dairy", 60.00, 4),
    ("Coca-Cola 500ml", "Beverages", 70.00, 3),
    ("Blue Band 250g", "Dairy", 150.00, 20),
    ("Omo Washing Powder 1kg", "Household", 240.00, 15),
    ("Colgate Toothpaste 100ml", "Personal Care", 130.00, 8),
    ("Masaa Exercise Book A4", "Stationery", 55.00, 40),
    ("Pringles Original 165g", "Snacks", 350.00, 2),
    ("Royco Mchuzi Mix 75g", "Other", 50.00, 60),
]

# Ensure export directories exist
os.makedirs(RECEIPTS_DIR, exist_ok=True)
