"""
Theme helpers for a consistent look across the M-Duka POS application.
"""
import tkinter as tk
from tkinter import ttk

import config


def apply_theme(root: tk.Tk) -> ttk.Style:
    """Configure ttk styles for a professional, modern look."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    # General
    style.configure(
        ".",
        font=("Segoe UI", 10),
        background=config.THEME_BG,
        foreground="#222222",
    )
    style.configure("TFrame", background=config.THEME_BG)
    style.configure(
        "Card.TFrame",
        background=config.THEME_WHITE,
        relief="solid",
        borderwidth=1,
    )
    style.configure(
        "Sidebar.TFrame",
        background="#13302a",
    )
    style.configure(
        "SidebarNav.TButton",
        background="#13302a",
        foreground="#ffffff",
        font=("Segoe UI", 11, "bold"),
        padding=(16, 10),
        borderwidth=0,
    )
    style.map(
        "SidebarNav.TButton",
        background=[("active", config.THEME_PRIMARY), ("!active", "#13302a")],
        foreground=[("active", "#ffffff"), ("!active", "#ffffff")],
    )
    style.configure(
        "Primary.TButton",
        background=config.THEME_PRIMARY,
        foreground="#ffffff",
        font=("Segoe UI", 10, "bold"),
        padding=(12, 6),
        borderwidth=0,
    )
    style.map(
        "Primary.TButton",
        background=[("active", "#0f4d29"), ("disabled", "#a0a0a0")],
    )
    style.configure(
        "Danger.TButton",
        background=config.THEME_ACCENT,
        foreground="#ffffff",
        font=("Segoe UI", 10, "bold"),
        padding=(12, 6),
        borderwidth=0,
    )
    style.map(
        "Danger.TButton",
        background=[("active", "#990000")],
    )
    style.configure(
        "Secondary.TButton",
        background="#e0e0e0",
        foreground="#222222",
        font=("Segoe UI", 10),
        padding=(10, 5),
    )
    style.configure("TLabel", background=config.THEME_BG, foreground="#222222")
    style.configure(
        "Title.TLabel",
        font=("Segoe UI", 16, "bold"),
        foreground=config.THEME_PRIMARY,
        background=config.THEME_BG,
    )
    style.configure(
        "Subtitle.TLabel",
        font=("Segoe UI", 12, "bold"),
        foreground="#333333",
        background=config.THEME_BG,
    )
    style.configure(
        "CardTitle.TLabel",
        font=("Segoe UI", 11, "bold"),
        foreground="#333333",
        background=config.THEME_WHITE,
    )
    style.configure(
        "CardValue.TLabel",
        font=("Segoe UI", 22, "bold"),
        foreground=config.THEME_PRIMARY,
        background=config.THEME_WHITE,
    )
    style.configure(
        "Alert.TLabel",
        font=("Segoe UI", 10, "bold"),
        foreground=config.THEME_ACCENT,
        background=config.THEME_BG,
    )
    style.configure(
        "Treeview",
        background=config.THEME_WHITE,
        fieldbackground=config.THEME_WHITE,
        rowheight=26,
        font=("Segoe UI", 10),
    )
    style.configure(
        "Treeview.Heading",
        background=config.THEME_PRIMARY,
        foreground="#ffffff",
        font=("Segoe UI", 10, "bold"),
    )
    style.map(
        "Treeview.Heading",
        background=[("active", "#0f4d29")],
    )
    style.configure(
        "TEntry",
        fieldbackground="#ffffff",
        bordercolor="#cccccc",
        lightcolor="#cccccc",
        darkcolor="#cccccc",
    )
    style.configure("TCombobox", fieldbackground="#ffffff")
    style.configure(
        "TLabelframe",
        background=config.THEME_BG,
        bordercolor=config.THEME_PRIMARY,
    )
    style.configure(
        "TLabelframe.Label",
        foreground=config.THEME_PRIMARY,
        font=("Segoe UI", 10, "bold"),
        background=config.THEME_BG,
    )
    style.configure(
        "StatusLow.TLabel",
        foreground=config.THEME_ORANGE,
        font=("Segoe UI", 10, "bold"),
    )
    style.configure(
        "StatusOut.TLabel",
        foreground=config.THEME_RED,
        font=("Segoe UI", 10, "bold"),
    )
    style.configure(
        "StatusOK.TLabel",
        foreground=config.THEME_GREEN,
        font=("Segoe UI", 10, "bold"),
    )
    return style


def format_money(value: float) -> str:
    """Format a monetary value consistently."""
    try:
        return f"{config.CURRENCY} {float(value):,.2f}"
    except (TypeError, ValueError):
        return f"{config.CURRENCY} 0.00"
