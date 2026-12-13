"""Wyglad: motyw w stylu Windows 11 (sv-ttk), kolory dla rysowanych elementow, ikona, pasek tytulu."""

import ctypes
import sys
from pathlib import Path
from tkinter import ttk

import sv_ttk

# Kolory elementow rysowanych recznie (reszte maluje motyw). "bg" musi byc rowne tlu motywu.
PALETTES = {
    "dark": {
        "bg": "#1c1c1c", "text": "#f2f2f2", "muted": "#9b9b9b", "field": "#2a2a2a", "key": "#2e2e2e",
        "key_hover": "#3a3a3a", "key_edge": "#141414", "border": "#404040", "accent": "#57c8ff",
        "accent_soft": "#1f4256", "good": "#6ccb5f", "bad": "#ff7b72", "warn": "#f2c063",
    },
    "light": {
        "bg": "#fafafa", "text": "#1a1a1a", "muted": "#6b6b6b", "field": "#ffffff", "key": "#ffffff",
        "key_hover": "#f0f0f0", "key_edge": "#c4c4c4", "border": "#d6d6d6", "accent": "#005fb8",
        "accent_soft": "#d4e8f9", "good": "#0f7b0f", "bad": "#c42b1c", "warn": "#9a5b00",
    },
}


def system_theme():
    """'dark' albo 'light' wedlug ustawien Windows."""
    try:
        import winreg

        path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return "light" if winreg.QueryValueEx(key, "AppsUseLightTheme")[0] else "dark"
    except (ImportError, OSError):
        return "dark"


def asset(name):
    """Sciezka do pliku z folderu assets, takze wewnatrz zbudowanego .exe."""
    base = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)
    return str(Path(base) / "assets" / name)


def apply(root, theme=None):
    """Ustawia motyw i zwraca palete kolorow."""
    theme = theme or system_theme()
    sv_ttk.set_theme(theme, root)
    style = ttk.Style(root)
    palette = PALETTES[theme]

    style.configure("Title.TLabel", font=("Segoe UI Semibold", 17))
    style.configure("Heading.TLabel", font=("Segoe UI Semibold", 11))
    style.configure("Muted.TLabel", foreground=palette["muted"])
    style.configure("Warn.TLabel", foreground=palette["warn"])
    style.configure("TNotebook.Tab", padding=(14, 6))
    root.option_add("*TCombobox*Listbox.font", "{Segoe UI} 10")

    try:
        root.iconbitmap(default=asset("icon.ico"))
    except Exception:  # brak ikony nie moze zatrzymac aplikacji
        pass
    _title_bar(root, theme == "dark")
    return palette


def _title_bar(root, dark):
    """Ciemny pasek tytulu okna (Windows 10/11)."""
    try:
        root.update_idletasks()
        window = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(int(dark))
        ctypes.windll.dwmapi.DwmSetWindowAttribute(window, 20, ctypes.byref(value), ctypes.sizeof(value))
    except (AttributeError, OSError):
        pass
