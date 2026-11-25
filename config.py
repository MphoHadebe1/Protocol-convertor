"""
config.py - Settings for the protocol monitor

Purpose:
    One place for every fixed value the app uses, so nothing is typed
    directly into other files. To change the app's behaviour, change it here.

What this file holds:
    - Serial link settings: baud rate, data bits, parity, stop bits
    - Timing limits: message gap, idle limit, timeout
    - How to recognise the protocol converter (FT232R chip, USB IDs, or a COM name)
    - Display limit: the most log rows kept on screen
    - settings_label(): returns the link settings as text, e.g. "9600 8N1"

What this file does NOT do:
    It contains no logic, opens no window and touches no COM port.
"""

# --- Serial link settings (shown as "9600 8N1") ---
BAUD_RATE = 9600
DATA_BITS = 8
PARITY = "N"        # "N" none, "E" even, "O" odd
STOP_BITS = 1

# --- Timing, in seconds ---
MESSAGE_GAP_S = 0.050   # chunks closer than this belong to one message row
IDLE_LIMIT_S = 1.0      # no data for this long -> Idle
TIMEOUT_S = 5.0         # no data for this long -> Timeout

# --- How to recognise the converter ---
CONVERTER_CHIP = "CH344"     # looked for in the port description
CONVERTER_VID = 0x1A86        # FTDI USB vendor ID
CONVERTER_PID = 0x55D5        # FT232R USB product ID
CONVERTER_COM_NAME = "COM4"     # e.g. "COM3" to force a port; None = auto-detect

# --- Display ---
MAX_LOG_ROWS = 1000


def settings_label():
    """Return the link settings as one short label, e.g. '9600 8N1'."""
    return f"{BAUD_RATE} {DATA_BITS}{PARITY}{STOP_BITS}"