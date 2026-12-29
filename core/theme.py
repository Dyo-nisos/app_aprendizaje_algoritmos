"""Design tokens shared by the Streamlit views and Plotly figures."""

from __future__ import annotations

# Palette: warm paper, deep forest green, amber and coral.
BG = "#F4F0E7"
BG_DEEP = "#ECE6DA"
CARD = "#FFFDF8"
INK = "#1B2721"
MUTED = "#647168"
BORDER = "#DDD6C7"
GRID = "#E9E2D5"

GREEN = "#0E6B5C"
GREEN_DARK = "#12372D"
GREEN_SOFT = "#DCEEE7"
GREEN_LIGHT = "#A8D5C8"

AMBER = "#F0A22E"
AMBER_SOFT = "#FBEBCF"
CORAL = "#DE5F43"
CORAL_SOFT = "#F9DED6"
BLUE = "#3F6FB6"
BLUE_SOFT = "#DCE6F4"
VIOLET = "#7557A6"
VIOLET_SOFT = "#E8E0F3"
SAGE = "#9BB3A7"
SAGE_SOFT = "#E3EBE5"
WHITE = "#FFFFFF"

SERIES = [GREEN, AMBER, CORAL, BLUE, VIOLET, "#7C8F3E", "#C7789A", "#4F8A8B"]

FONT_SANS = "Carlito, 'Segoe UI', 'DejaVu Sans', sans-serif"
FONT_SERIF = "Caladea, Georgia, 'DejaVu Serif', serif"
FONT_MONO = "'DejaVu Sans Mono', 'Courier New', monospace"

PLOTLY_CONFIG = {
    "displayModeBar": False,
    "displaylogo": False,
    "responsive": True,
    "scrollZoom": False,
}

# Accent assigned to each topic, used in headers, badges and charts.
TOPIC_ACCENTS = {
    "asintotica": GREEN,
    "recurrencias": CORAL,
    "ordenacion": BLUE,
    "estructuras": VIOLET,
    "texto": "#B36B1E",
    "grafos": GREEN,
    "diseno": CORAL,
    "complejidad": "#3D4E7A",
}
