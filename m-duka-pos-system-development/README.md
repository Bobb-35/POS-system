# M-Duka POS System

A comprehensive Point of Sale (POS) system built with Python and tkinter, designed for small to medium-sized retail shops. M-Duka POS provides inventory management, sales tracking, user authentication, and reporting capabilities.

## Features

- **User Authentication**: Secure login system with admin and cashier roles
- **Inventory Management**: Track products, categories, stock levels, and pricing
- **Sales Management**: Process transactions with real-time inventory updates
- **Admin Dashboard**: Full control over products, users, inventory, and system settings
- **Cashier Dashboard**: Process sales efficiently with low-stock alerts
- **Receipt Generation**: Digital and printable receipts for customer transactions
- **Reporting**: Comprehensive sales reports and inventory analytics
- **Database Management**: SQLite database with automatic initialization
- **Password Security**: Bcrypt password hashing for user accounts

## System Requirements

- Python 3.8 or higher
- tkinter (usually included with Python)
- SQLite3 (usually included with Python)

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd m-duka-pos-system-development
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv .venv
   ```

3. **Activate the virtual environment**
   - On Windows:
     ```bash
     .venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source .venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   pip install -r mduka_pos/requirements.txt
   ```

## Usage

1. **Start the application**
   ```bash
   python mduka_pos/main.py
   ```

2. **Login Credentials**
   - Default admin account:
     - Username: `admin`
     - Password: `admin123`

3. **User Roles**
   - **Admin**: Full system access including user management, product management, and reporting
   - **Cashier**: Process sales, view inventory, and generate receipts

## Project Structure

```
m-duka-pos-system-development/
├── mduka_pos/                 # Main application package
│   ├── main.py               # Application entry point
│   ├── config.py             # Configuration settings
│   ├── requirements.txt       # Python dependencies
│   ├── database/              # Database layer
│   │   ├── __init__.py
│   │   └── db_manager.py     # Database operations (singleton)
│   ├── gui/                   # User interface components
│   │   ├── __init__.py
│   │   ├── login_window.py   # Login interface
│   │   ├── admin_dashboard.py
│   │   ├── cashier_dashboard.py
│   │   ├── inventory_screen.py
│   │   ├── product_form.py
│   │   ├── receipt_dialog.py
│   │   ├── reports_screen.py
│   │   ├── sales_screen.py
│   │   ├── user_management.py
│   │   └── theme.py          # UI theme configuration
│   ├── managers/              # Business logic layer
│   │   ├── __init__.py
│   │   ├── auth_manager.py   # Authentication & session
│   │   ├── inventory_manager.py
│   │   ├── report_manager.py
│   │   └── sales_manager.py
│   └── models/                # Data models
│       ├── __init__.py
│       ├── product.py
│       ├── sale.py
│       ├── sale_item.py
│       └── user.py
├── scripts/                   # Utility scripts
│   └── add_cashier.py        # Script to add new cashier users
├── exports/                   # Generated reports and receipts
│   └── receipts/
├── .gitignore
└── README.md
```

## Configuration

Edit `mduka_pos/config.py` to customize:
- Shop name and location
- Currency (default: KES - Kenyan Shilling)
- Product categories
- Window sizes and colors
- Database path
- Default admin credentials (for first-time setup)

## Key Technologies

- **GUI Framework**: tkinter (Python's standard GUI library)
- **Database**: SQLite3
- **Security**: bcrypt for password hashing
- **PDF Generation**: fpdf2 for receipt generation
- **Threading**: Thread-safe singleton pattern for database operations

## Default Credentials

⚠️ **Important**: Change the default admin password immediately after first login!

- Username: `admin`
- Password: `admin123`

## Features Overview

### Admin Features
- Create and manage user accounts
- Add, edit, and delete products
- Manage product categories and pricing
- View inventory status and low-stock alerts
- Access comprehensive sales reports
- Generate and view system reports

### Cashier Features
- Process customer sales
- View available inventory
- Receive low-stock notifications
- Generate and print receipts
- Quick product search

## Database

The system uses SQLite database (`mduka_pos.db`) with the following main tables:
- **users**: User accounts and roles
- **products**: Product inventory
- **sales**: Transaction records
- **sales_items**: Individual items in sales

Database is automatically initialized on first run with default tables and data.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is open source and available under the MIT License.

## Support

For issues, questions, or suggestions, please open an issue on the repository.

## Changelog

### Version 1.0.0
- Initial release
- Core POS functionality
- User authentication
- Inventory management
- Sales processing
- Receipt generation
- Admin dashboard
- Reporting features
