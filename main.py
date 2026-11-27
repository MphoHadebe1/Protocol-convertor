"""
main.py - Starts the protocol monitor

Purpose:
    The one file you run to open the app:
        python main.py

What it does (Step 9):
    Creates the monitor core and the window, starts the port watcher, and
    connects the pieces:
        port appeared  -> core: Detected -> open the port -> core: Connected
        bytes received -> core.on_bytes(data)          (reader thread)
        port lost      -> core: Error -> core: Disconnected
    The window only reads from the core; it never opens a port.

What this file holds:
    - Connector: the small piece of glue that opens and closes the
      SerialLink in response to watcher events, and reports every change
      to the core. It holds the open link so it can be closed; it keeps no
      app state (the core owns all of that).

Threads:
    Connector methods run on the watcher thread or the serial reader
    thread. They only call core methods, which are thread-safe. They never
    touch the window.

What this file does NOT do:
    It holds no settings and draws nothing.
"""

import threading
import time

import config
from models import ConnectionState
from monitor_core import MonitorCore
from port_watcher import DETECTED, PortWatcher
from serial_link import PortOpenError, SerialLink
from ui.app_window import AppWindow


class Connector:
    """Opens the port when the converter appears and reports the result."""

    def __init__(self, core):
        """Create a connector.

        Args:
            core: the MonitorCore that is told about every change.
        """
        self._core = core
        self._link = None
        self._state_lock = threading.Lock()     # guards self._link
        self._teardown_lock = threading.Lock()  # one loss is shown at a time
        self._closing = False

    # ----- events from the watcher -----

    def on_port_event(self, event, port):
        """Handle a watcher event. Runs on the watcher thread.

        Args:
            event: DETECTED or LOST from port_watcher.
            port: the ConverterPort the event is about.
        """
        if event == DETECTED:
            self._connect(port)
        else:
            self._lost(None)

    # ----- connect -----

    def _connect(self, port):
        core = self._core
        with self._state_lock:
            if self._closing or self._link is not None:
                return

        core.set_connection(
            ConnectionState.DETECTED, port.port_name, port.device_name)
        time.sleep(config.STATUS_HOLD_S)    # long enough to be seen

        link = SerialLink(port.port_name)
        try:
            link.open()
        except PortOpenError as error:
            # Step 13 puts this text on screen; for now it goes to the terminal.
            print(error)
            core.set_connection(ConnectionState.ERROR)
            return

        with self._state_lock:
            if self._closing:
                link.stop()
                return
            self._link = link

        link.start(core.on_bytes, lambda reason: self._lost(link, reason))
        core.set_connection(ConnectionState.CONNECTED)

    # ----- loss -----

    def _lost(self, link, reason=None):
        """The port went away.

        Args:
            link: the SerialLink that reported the loss, or None when the
                watcher reports it. Ignored if that link was already handled.
            reason: text from the serial link (not shown yet).
        """
        core = self._core
        with self._state_lock:
            current = self._link
            if link is not None and current is not link:
                return          # already handled by the other path
            self._link = None

        if current is not None:
            current.stop()      # safe from the reader thread itself

        with self._teardown_lock:
            if self._closing:
                return
            if current is not None:
                core.set_connection(ConnectionState.ERROR)
                time.sleep(config.STATUS_HOLD_S)
            core.set_connection(ConnectionState.DISCONNECTED)

    # ----- shutdown -----

    def shutdown(self):
        """Close the port when the window closes. Shows nothing."""
        with self._state_lock:
            self._closing = True
            link, self._link = self._link, None
        if link is not None:
            link.stop()


def main():
    """Open the window and keep it open until it is closed."""
    core = MonitorCore()
    window = AppWindow(core)
    connector = Connector(core)
    watcher = PortWatcher()

    def on_close():
        watcher.stop()
        connector.shutdown()
        window.destroy()

    window.protocol("WM_DELETE_WINDOW", on_close)
    watcher.start(connector.on_port_event)

    window.mainloop()


if __name__ == "__main__":
    main()