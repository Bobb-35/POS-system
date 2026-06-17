"""
M-Duka POS System - Application Entry Point
"""
import sys
import os
import tkinter as tk
from tkinter import messagebox

# Ensure we can run from any directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import DatabaseManager
from gui.login_window import LoginWindow


def main():
    """Initialize the application, database, and launch the login window."""
    try:
        # Initialize database (creates tables and seeds defaults)
        DatabaseManager()

        # Create the root window and hide it
        root = tk.Tk()
        root.withdraw()

        # Open login window as a Toplevel
        login_window = LoginWindow(root)

        # Run the main loop
        root.mainloop()
    except Exception as e:
        messagebox.showerror(
            "Application Error",
            f"Failed to start M-Duka POS System:\n{str(e)}"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
