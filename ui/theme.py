"""
ui/theme.py - Colours, fonts, sizes and spacing for the window

Purpose:
    The only list of colours, fonts and spacing in the app. Every panel
    reads from here, so changing the look means editing this file only.
    Values follow STRUCTURE.md ("Look of the window").

What this file holds:
    - Window title and sizes (starts 1100 x 720, minimum 960 x 640)
    - Light palette: page #F4F6F8, white cards, borders, text
    - State colours: accent blue #2563EB, connected green #1F8A4C,
      disconnected/idle grey #6B7280, error red #C24141, timeout amber #B45309
    - PILL_COLORS: pill background and text colour for each connection state
    - COMM_COLORS: text colour for each communication state
    - Diagram colours: box fill, box outline, and the line when resting,
      connected or in error
    - Fonts: Segoe UI for labels (ui_font) and Consolas for hex and log
      text (mono_font)
    - Spacing: 16 px card padding, 12 px gap, 12 px corner radius

What this file does NOT do:
    It draws nothing and creates no widgets.
"""

from models import CommState, ConnectionState

# ----- window -----
APPEARANCE_MODE = "light"
WINDOW_TITLE = "Protocol monitor"
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 720
WINDOW_MIN_WIDTH = 960
WINDOW_MIN_HEIGHT = 640

# ----- page and cards -----
BG = "#F4F6F8"            # soft grey page
SURFACE = "#FFFFFF"       # white cards
BORDER = "#DDE2E8"
BUTTON_HOVER = "#EEF2F6"

# ----- text -----
TEXT = "#18202B"
TEXT_MUTED = "#6B7280"    # same muted grey as Disconnected / Idle
TEXT_FAINT = "#9CA3AF"

# ----- state colours -----
ACCENT = "#2563EB"        # active direction, primary emphasis
GREY = "#6B7280"          # disconnected, idle
GREEN = "#1F8A4C"         # connected
RED = "#C24141"           # error
AMBER = "#B45309"         # timeout

# soft backgrounds for the status pill
GREY_SOFT = "#EEF1F5"
BLUE_SOFT = "#DBEAFE"
GREEN_SOFT = "#DDF1E4"
RED_SOFT = "#F9E2E2"

# (background, text) for the connection pill
PILL_COLORS = {
    ConnectionState.DISCONNECTED: (GREY_SOFT, GREY),
    ConnectionState.DETECTED: (BLUE_SOFT, ACCENT),
    ConnectionState.CONNECTED: (GREEN_SOFT, GREEN),
    ConnectionState.ERROR: (RED_SOFT, RED),
}

# text colour for the communication state
COMM_COLORS = {
    CommState.IDLE: GREY,
    CommState.ACTIVE: ACCENT,
    CommState.TIMEOUT: AMBER,
}

# ----- diagram -----
BOX_FILL = "#EEF1F5"
BOX_OUTLINE = "#C9CFD8"
LINE_REST = "#B3BBC7"
LINE_CONNECTED = GREEN
LINE_ERROR = RED

# ----- fonts -----
FONT_UI = "Segoe UI"
FONT_MONO = "Consolas"

SIZE_SMALL = 11
SIZE_BODY = 13
SIZE_LARGE = 16


def ui_font(size=SIZE_BODY, bold=False):
    """Return a label font as a (family, size, weight) tuple."""
    return (FONT_UI, size, "bold" if bold else "normal")


def mono_font(size=SIZE_BODY, bold=False):
    """Return the fixed-width font used for hex and log text."""
    return (FONT_MONO, size, "bold" if bold else "normal")


# ----- spacing and shape -----
PAD = 16              # outside edge of the window
GAP = 12              # between cards
CARD_PAD = 16         # inside a card
CARD_RADIUS = 12
BUTTON_HEIGHT = 36
BUTTON_RADIUS = 8