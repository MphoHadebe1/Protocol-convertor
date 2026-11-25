"""
main.py - Starts the protocol monitor

Purpose:
    The one file you run to open the app:
        python main.py

What it does now (Step 8):
    Opens the empty window and nothing else. It does not start the port
    watcher or the serial link yet; Step 9 adds that.

What this file does NOT do:
    It holds no settings, state or drawing code.
"""

from ui.app_window import AppWindow


def main():
    """Open the window and keep it open until it is closed."""
    AppWindow().mainloop()


if __name__ == "__main__":
    main()