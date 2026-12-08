"""Deep Steel-Navy & Electric Cobalt-Amber visual identity and TTK styling."""

from __future__ import annotations

import ctypes
import os
import tkinter as tk
from tkinter import ttk


# Bespoke Visual Identity Palette
PALETTE = {
    "bg_canvas": "#0F172A",       # Deep Steel-Navy canvas
    "bg_surface": "#1E293B",      # Elevated card surface
    "bg_surface_alt": "#162033",  # Subtle alternating row / input bg
    "bg_hover": "#273549",        # Hover surface
    "border": "#334155",          # Subtle slate borders
    "primary": "#3B82F6",         # Electric Cobalt primary accent
    "primary_hover": "#2563EB",   # Darker cobalt hover
    "amber": "#F59E0B",           # Amber churn / hotspot highlight
    "amber_dim": "#B45309",
    "emerald": "#10B981",         # Emerald additions badge
    "crimson": "#EF4444",         # Crimson deletions / high-risk badge
    "text_primary": "#F8FAFC",    # Crisp text
    "text_secondary": "#CBD5E1",  # Secondary slate text
    "text_muted": "#94A3B8",      # Muted caption text
    "heat_0": "#152033",          # Heatmap intensity 0 (empty)
    "heat_1": "#1D3A6E",          # Heatmap intensity 1
    "heat_2": "#2563EB",          # Heatmap intensity 2 (cobalt)
    "heat_3": "#3B82F6",          # Heatmap intensity 3 (electric cobalt)
    "heat_4": "#F59E0B",          # Heatmap intensity 4 (peak amber)
}

FONTS = {
    "title": ("Segoe UI", 14, "bold"),
    "subtitle": ("Segoe UI", 9, "normal"),
    "section": ("Segoe UI", 10, "bold"),
    "kpi_label": ("Segoe UI", 8, "bold"),
    "kpi_value": ("Segoe UI", 18, "bold"),
    "kpi_sub": ("Segoe UI", 8, "normal"),
    "body": ("Segoe UI", 9, "normal"),
    "body_bold": ("Segoe UI", 9, "bold"),
    "mono": ("Consolas", 9, "normal"),
    "mono_small": ("Consolas", 8, "normal"),
}


def enable_windows_dpi_awareness() -> None:
    """Enable per-monitor High-DPI awareness on Windows 10/11 before creating Tk root."""
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def apply_windows_dark_titlebar(window: tk.Tk | tk.Toplevel) -> None:
    """Request dark immersive window titlebar on Windows 10 (1903+) / Windows 11."""
    if os.name != "nt":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1)
        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20 (Win11 / Win10 20H1+)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
    except Exception:
        pass


def apply_studio_theme(root: tk.Tk) -> ttk.Style:
    """Configure TTK widgets with the Deep Steel-Navy & Electric Cobalt-Amber palette."""
    root.configure(bg=PALETTE["bg_canvas"])
    style = ttk.Style(root)
    style.theme_use("clam")

    # General Frame & Label
    style.configure("Studio.TFrame", background=PALETTE["bg_canvas"])
    style.configure("Card.TFrame", background=PALETTE["bg_surface"], relief="flat")
    style.configure("Toolbar.TFrame", background=PALETTE["bg_surface"])

    style.configure(
        "Studio.TLabel",
        background=PALETTE["bg_canvas"],
        foreground=PALETTE["text_primary"],
        font=FONTS["body"],
    )
    style.configure(
        "Card.TLabel",
        background=PALETTE["bg_surface"],
        foreground=PALETTE["text_primary"],
        font=FONTS["body"],
    )
    style.configure(
        "Muted.TLabel",
        background=PALETTE["bg_surface"],
        foreground=PALETTE["text_muted"],
        font=FONTS["subtitle"],
    )

    # Buttons
    style.configure(
        "Primary.TButton",
        background=PALETTE["primary"],
        foreground=PALETTE["text_primary"],
        font=FONTS["body_bold"],
        borderwidth=0,
        focusthickness=0,
        padding=(12, 6),
    )
    style.map(
        "Primary.TButton",
        background=[("active", PALETTE["primary_hover"]), ("disabled", PALETTE["border"])],
        foreground=[("disabled", PALETTE["text_muted"])],
    )

    style.configure(
        "Secondary.TButton",
        background=PALETTE["bg_hover"],
        foreground=PALETTE["text_primary"],
        font=FONTS["body"],
        borderwidth=1,
        bordercolor=PALETTE["border"],
        padding=(10, 6),
    )
    style.map(
        "Secondary.TButton",
        background=[("active", PALETTE["border"])],
    )

    style.configure(
        "Amber.TButton",
        background=PALETTE["amber"],
        foreground="#0F172A",
        font=FONTS["body_bold"],
        borderwidth=0,
        padding=(10, 6),
    )
    style.map(
        "Amber.TButton",
        background=[("active", "#D97706")],
    )

    # Combobox & Entry
    style.configure(
        "Studio.TCombobox",
        fieldbackground=PALETTE["bg_canvas"],
        background=PALETTE["bg_surface"],
        foreground=PALETTE["text_primary"],
        arrowcolor=PALETTE["primary"],
        bordercolor=PALETTE["border"],
        lightcolor=PALETTE["border"],
        darkcolor=PALETTE["border"],
        padding=(6, 4),
    )
    style.map(
        "Studio.TCombobox",
        fieldbackground=[("readonly", PALETTE["bg_canvas"])],
        foreground=[("readonly", PALETTE["text_primary"])],
        selectbackground=[("readonly", PALETTE["primary"])],
        selectforeground=[("readonly", PALETTE["text_primary"])],
    )

    style.configure(
        "Studio.TEntry",
        fieldbackground=PALETTE["bg_canvas"],
        foreground=PALETTE["text_primary"],
        insertcolor=PALETTE["text_primary"],
        bordercolor=PALETTE["border"],
        padding=(6, 4),
    )

    style.configure(
        "Studio.TCheckbutton",
        background=PALETTE["bg_surface"],
        foreground=PALETTE["text_secondary"],
        font=FONTS["body"],
        indicatorbackground=PALETTE["bg_canvas"],
        indicatorforeground=PALETTE["primary"],
    )
    style.map(
        "Studio.TCheckbutton",
        background=[("active", PALETTE["bg_surface"])],
        foreground=[("active", PALETTE["text_primary"])],
    )

    # Notebook Tabs
    style.configure(
        "Studio.TNotebook",
        background=PALETTE["bg_canvas"],
        borderwidth=0,
        tabmargins=(0, 0, 0, 0),
    )
    style.configure(
        "Studio.TNotebook.Tab",
        background=PALETTE["bg_surface"],
        foreground=PALETTE["text_muted"],
        font=FONTS["body_bold"],
        padding=(16, 8),
        borderwidth=0,
    )
    style.map(
        "Studio.TNotebook.Tab",
        background=[("selected", PALETTE["bg_hover"]), ("active", PALETTE["bg_hover"])],
        foreground=[("selected", PALETTE["primary"]), ("active", PALETTE["text_primary"])],
    )

    # Treeview
    style.configure(
        "Studio.Treeview",
        background=PALETTE["bg_surface"],
        fieldbackground=PALETTE["bg_surface"],
        foreground=PALETTE["text_primary"],
        bordercolor=PALETTE["border"],
        borderwidth=0,
        rowheight=28,
        font=FONTS["body"],
    )
    style.configure(
        "Studio.Treeview.Heading",
        background=PALETTE["bg_canvas"],
        foreground=PALETTE["text_secondary"],
        font=FONTS["kpi_label"],
        borderwidth=0,
        padding=(8, 6),
    )
    style.map(
        "Studio.Treeview",
        background=[("selected", "#1D4ED8")],
        foreground=[("selected", PALETTE["text_primary"])],
    )
    style.map(
        "Studio.Treeview.Heading",
        background=[("active", PALETTE["bg_hover"])],
    )

    # Scrollbar
    style.configure(
        "Studio.Vertical.TScrollbar",
        background=PALETTE["bg_surface"],
        troughcolor=PALETTE["bg_canvas"],
        bordercolor=PALETTE["bg_canvas"],
        arrowcolor=PALETTE["text_muted"],
        relief="flat",
    )

    # Combobox dropdown listbox dark colors
    root.option_add("*TCombobox*Listbox.background", PALETTE["bg_surface"])
    root.option_add("*TCombobox*Listbox.foreground", PALETTE["text_primary"])
    root.option_add("*TCombobox*Listbox.selectBackground", PALETTE["primary"])
    root.option_add("*TCombobox*Listbox.selectForeground", PALETTE["text_primary"])

    return style
