"""
ui/theme.py - Colours, fonts, sizes and spacing for the window

Purpose:
    The only list of colours, fonts and spacing in the app. Every panel
    reads from here, so changing the look means editing this file only.
    Values follow STRUCTURE.md ("Look of the window").

What this file holds:
    - Window title and sizes (starts 1100 x 720, minimum 960 x 640)
    - Dark slate palette: page, cards, borders, text (deep blue-grey, not
      black, so the coloured parts stand out without glaring)
    - State colours: connected green, disconnected/idle grey, error red,
      timeout amber, accent blue
    - PILL_COLORS: pill background and text colour for each connection state
    - COMM_COLORS: text colour for each communication state
    - DIRECTION_COLORS: one colour per direction (cyan to the PC, violet to
      the converter), used by the diagram light and the log rows
    - Button colours: one (normal, hover) pair per button
    - Diagram colours: box fill, box outline, and the line when resting
    - Fonts: Segoe UI for labels (ui_font) and Consolas for hex and log
      text (mono_font); the log table uses the smaller SIZE_LOG
    - Spacing: 16 px card padding, 12 px gap, 12 px corner radius
    - mix(): blends two colours, used to fade the moving light

What this file does NOT do:
    It draws nothing and creates no widgets.
"""

from models import CommState, ConnectionState, Direction

# ----- window -----
APPEARANCE_MODE = "dark"
WINDOW_TITLE = "Protocol monitor"
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 720
WINDOW_MIN_WIDTH = 960
WINDOW_MIN_HEIGHT = 640

# ----- page and cards -----
BG = "#0F1520"            # deep slate page
SURFACE = "#171F2E"       # cards
SURFACE_ALT = "#1B2536"   # every second log row
TABLE_HEAD = "#212D43"    # log column header band
BORDER = "#27334B"
BUTTON_HOVER = "#212D43"

# ----- text -----
TEXT = "#E8EDF5"
TEXT_MUTED = "#93A0B5"
TEXT_FAINT = "#5E6B82"

# ----- state colours -----
ACCENT = "#4C8DFF"        # primary emphasis
GREY = "#8A96AB"          # disconnected, idle
GREEN = "#34C77B"         # connected
RED = "#F0605D"           # error
AMBER = "#F2A03D"         # timeout

# soft backgrounds for the status pill and the coloured boxes
GREY_SOFT = "#222C3E"
BLUE_SOFT = "#1B3358"
GREEN_SOFT = "#15382B"
RED_SOFT = "#3F1F26"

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

# ----- directions -----
DIRECTION_COLORS = {
    Direction.TO_PC: "#3CC8F0",          # cyan
    Direction.TO_CONVERTER: "#B48CFF",   # violet
    Direction.BOTH: ACCENT,
}

# ----- buttons: (normal, hover) -----
BUTTON_TEXT = "#FFFFFF"
BTN_CLEAR = ("#D9534F", "#E5645F")
BTN_PAUSE = ("#C98A1B", "#DB9A2B")
BTN_RESUME = ("#12A5B4", "#1BB8C8")
BTN_SAVE = ("#27A862", "#31BC72")
BTN_SCROLL_ON = ("#3B7BF0", "#5089F5")
BTN_SCROLL_OFF = ("#3A465E", "#46546F")

# ----- diagram -----
BOX_FILL = "#1F2A3F"
BOX_OUTLINE = "#33425E"
LINE_REST = "#4A5B7A"
LINE_CONNECTED = GREEN
LINE_ERROR = RED

# ----- fonts -----
FONT_UI = "Segoe UI"
FONT_MONO = "Consolas"

SIZE_SMALL = 11
SIZE_BODY = 13
SIZE_LARGE = 16
SIZE_LOG = 11             # the log table is a size smaller than the rest


def ui_font(size=SIZE_BODY, bold=False):
    """Return a label font as a (family, size, weight) tuple."""
    return (FONT_UI, size, "bold" if bold else "normal")


def mono_font(size=SIZE_BODY, bold=False):
    """Return the fixed-width font used for hex and log text."""
    return (FONT_MONO, size, "bold" if bold else "normal")


def mix(colour_a, colour_b, amount):
    """Blend two '#RRGGBB' colours.

    Args:
        colour_a: the colour at amount 0.
        colour_b: the colour at amount 1.
        amount: 0.0 to 1.0 (values outside are clamped).
    """
    amount = max(0.0, min(1.0, amount))
    a = [int(colour_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(colour_b[i:i + 2], 16) for i in (1, 3, 5)]
    r, g, bl = (round(x + (y - x) * amount) for x, y in zip(a, b))
    return f"#{r:02X}{g:02X}{bl:02X}"


# ----- spacing and shape -----
PAD = 16              # outside edge of the window
GAP = 12              # between cards
CARD_PAD = 16         # inside a card
CARD_RADIUS = 12
BUTTON_HEIGHT = 36
BUTTON_RADIUS = 8
