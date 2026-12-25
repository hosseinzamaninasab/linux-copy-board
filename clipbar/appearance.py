"""Persistent, accessible color themes and font preferences for Qt widgets."""
from __future__ import annotations
import re
from clipbar.qt import QApplication, QColor, QFont, QFontDatabase
from clipbar.settings import Settings

# name, deepest surface, raised surface, selection surface, border, accent, text, muted
THEMES = {
    "emerald": ("Emerald & Gold", "#101914", "#25382e", "#345244", "#77a487", "#eaca84", "#f4f7ef", "#b4c3b9"),
    "terracotta": ("Terracotta", "#201715", "#3b2823", "#5a392e", "#c17a61", "#f4b29a", "#fff4ea", "#d9bfb2"),
    "neon": ("Neon Circuit", "#100f1c", "#242038", "#39315a", "#8e79f7", "#92ffd9", "#f8f6ff", "#c8c0e0"),
    "orange": ("Amber Orange", "#1a160f", "#37291a", "#573c20", "#c58d43", "#ffc378", "#fff5e7", "#d8c5a9"),
    "ocean": ("Midnight Ocean", "#101924", "#203447", "#304c66", "#6aadc8", "#9de4ff", "#f1f8ff", "#b9d1e4"),
    "plum": ("Velvet Plum", "#1d1422", "#342439", "#513653", "#b680ba", "#f4c2ed", "#fff3ff", "#d9bddb"),
}

# Role-based replacement of the original emerald palette. Keep semantic warning,
# success and destructive colors intact; do not alter user-authored item colors.
ROLE_COLORS = {
    "deep": "#101914 #131e1a #101c15 #17271f #17251e #1a2821",
    "surface": "#22382d #1c3025 #1b2a23 #21332a #25382e #22372c #23382b #263b30 #223b2c #243f30",
    "selected": "#2c493a #2a4635 #294734 #2f4d38 #345244 #385744 #385e44 #386044 #34684e #407c52 #4b725b #54a978",
    "border": "#42634c #49735b #547961 #557a61 #56806a #568968 #5b8068 #77a487 #76b68d #6f8b79 #8da78f #87c6a5",
    "accent": "#eaca84 #f1d89e #e4d8ad #b89a56",
    "text": "#f4f7ef #e0e9df #d3e2d6 #d0ddd1",
    "muted": "#b4c3b9 #adbaaf #c3d1c5 #9daf9f #a2b9a9 #8ba395 #bed4c4 #b7e4c1",
}
_ROLES = {color: role for role, colors in ROLE_COLORS.items() for color in colors.split()}
_HEX = re.compile(r"#[0-9a-fA-F]{6}(?![0-9a-fA-F])")

def render_style(source: str, theme: str) -> str:
    if theme == "emerald":
        return source
    _, *colors = THEMES.get(theme, THEMES["emerald"])
    palette = dict(zip(("deep", "surface", "selected", "border", "accent", "text", "muted"), colors))
    return _HEX.sub(lambda m: palette.get(_ROLES.get(m.group().lower()), m.group()), source)

def apply_style(widget, source: str) -> None:
    # Preserve the source so switching back reproduces it exactly, including
    # dynamic state changes (e.g. captured/paused and editor dirty status).
    widget._lcb_base_style = source
    widget.setStyleSheet(render_style(source, Settings.shared().theme))

def configure_font(app) -> None:
    font = QFont()
    # Times New Roman is proprietary and not shipped. Liberation Serif is an
    # open, metrically compatible substitute; Vazirmatn remains a script fallback.
    families = QFontDatabase.families()
    latin = next((name for name in ("Times New Roman", "Liberation Serif", "DejaVu Serif") if name in families), "Serif")
    font.setFamilies([latin, "Vazirmatn",
                      "Noto Sans Arabic", "Noto Color Emoji", "Serif"])
    font.setPointSizeF(11)
    app.setFont(font)

def refresh_theme() -> None:
    from clipbar.qt import QPalette
    app = QApplication.instance()
    if app is None:
        return
    theme = Settings.shared().theme
    _, deep, surface, selected, border, accent, text, muted = THEMES[theme]
    palette = app.palette()
    roles = QPalette.ColorRole
    for role, color in ((roles.Window, deep), (roles.Base, surface),
                        (roles.AlternateBase, deep), (roles.Button, surface),
                        (roles.WindowText, text), (roles.Text, text),
                        (roles.ButtonText, text), (roles.Highlight, selected),
                        (roles.HighlightedText, text), (roles.Link, accent),
                        (roles.ToolTipBase, surface), (roles.ToolTipText, text),
                        (roles.PlaceholderText, muted)):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    for widget in app.allWidgets():
        original = getattr(widget, "_lcb_base_style", None)
        if original is not None:
            widget.setStyleSheet(render_style(original, theme))
