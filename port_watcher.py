"""
port_watcher.py - Watches the COM port list for the protocol converter

Purpose:
    Tells the app when the converter is plugged in or removed. It only
    looks at the list of COM ports the PC reports. It never opens a port
    and never reads bytes (that is serial_link's job, in the next step).

What this file holds:
    - ConverterPort: the port name (e.g. "COM3") and device name (e.g. "FT232R")
    - find_converter(ports): picks the converter out of a list of ports
    - PortWatcher:
        poll()            checks the list once and returns what changed
        current           the converter right now, or None
        start(callback)   checks every POLL_INTERVAL_S seconds on its own
                          thread and calls callback(event, ConverterPort)
        stop()            stops that thread
    - Events: DETECTED ("detected") and LOST ("lost")

How the converter is recognised (see config.py):
    1. If CONVERTER_COM_NAME is set, only that COM port counts.
    2. Otherwise a port with the converter's USB vendor and product ID counts.
    3. Otherwise a port whose description or product text contains the
       chip name (FT232R) counts.

How to run it on its own (from the protocol_monitor folder):
    python port_watcher.py
    Leave it running, plug and unplug the converter, press Ctrl+C to stop.

What this file does NOT do:
    It does not open the port, read bytes, or draw anything.
"""

import threading
import time
from dataclasses import dataclass

from serial.tools import list_ports

import config

POLL_INTERVAL_S = 0.5

DETECTED = "detected"
LOST = "lost"


@dataclass(frozen=True)
class ConverterPort:
    """The converter as the PC sees it."""
    port_name: str      # e.g. "COM3"
    device_name: str    # e.g. "FT232R"


def _match_device_name(info):
    """Return the device name if this port is the converter, else None.

    Args:
        info: one entry from serial.tools.list_ports.comports().

    Returns:
        The device name as a string, or None if the port does not match.
    """
    description = getattr(info, "description", None) or ""
    product = getattr(info, "product", None) or ""
    readable_name = product or description

    # 1. A COM name set in config.py overrides everything else.
    if config.CONVERTER_COM_NAME:
        if info.device.upper() == config.CONVERTER_COM_NAME.upper():
            return readable_name or config.CONVERTER_CHIP
        return None

    # 2. USB vendor and product ID.
    vid = getattr(info, "vid", None)
    pid = getattr(info, "pid", None)
    if vid == config.CONVERTER_VID and pid == config.CONVERTER_PID:
        return config.CONVERTER_CHIP

    # 3. Chip name in the description or product text.
    chip = config.CONVERTER_CHIP.lower()
    if chip in description.lower() or chip in product.lower():
        return readable_name

    return None


def find_converter(ports):
    """Pick the converter out of a list of ports.

    Args:
        ports: iterable of entries like those from comports().

    Returns:
        A ConverterPort, or None if no port matches. If several match,
        the first by port name is used.
    """
    matches = []
    for info in ports:
        device_name = _match_device_name(info)
        if device_name is not None:
            matches.append(ConverterPort(info.device, device_name))
    if not matches:
        return None
    return sorted(matches, key=lambda m: m.port_name)[0]


class PortWatcher:
    """Remembers whether the converter is present and reports changes."""

    def __init__(self, list_func=None):
        """Create a watcher.

        Args:
            list_func: function returning the current port list. Defaults
                to the real list from pyserial; tests pass a fake one.
        """
        self._list_func = list_func or list_ports.comports
        self._lock = threading.Lock()
        self._current = None
        self._stop = threading.Event()
        self._thread = None
        self.last_error = None

    @property
    def current(self):
        """The converter right now (a ConverterPort), or None."""
        with self._lock:
            return self._current

    def poll(self):
        """Check the port list once.

        Returns:
            A list of (event, ConverterPort) pairs, oldest first. Empty if
            nothing changed. If the port list cannot be read, nothing is
            reported and the last known state is kept; the problem is in
            last_error.
        """
        try:
            found = find_converter(self._list_func())
        except Exception as error:   # keep the watcher alive on odd systems
            self.last_error = error
            return []
        self.last_error = None

        events = []
        with self._lock:
            previous = self._current
            same_port = (found is not None and previous is not None
                         and found.port_name == previous.port_name)
            if same_port:
                self._current = found
            elif found != previous:
                if previous is not None:
                    events.append((LOST, previous))
                if found is not None:
                    events.append((DETECTED, found))
                self._current = found
        return events

    def start(self, callback):
        """Start checking in the background.

        Args:
            callback: function taking (event, ConverterPort), called on the
                watcher's own thread for every change.
        """
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()

        def loop():
            for event in self.poll():
                callback(*event)
            while not self._stop.wait(POLL_INTERVAL_S):
                for event in self.poll():
                    callback(*event)

        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop the background checking."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)


def _describe(event, port):
    if event == DETECTED:
        return f"Detected: {port.port_name} ({port.device_name})"
    return f"Port lost: {port.port_name} ({port.device_name})"


def main():
    """Print converter changes until Ctrl+C."""
    watcher = PortWatcher()
    events = watcher.poll()
    if events:
        for event, port in events:
            print(_describe(event, port))
    else:
        print("Disconnected: no converter found. Waiting for it...")

    last_error_text = None
    try:
        while True:
            time.sleep(POLL_INTERVAL_S)
            for event, port in watcher.poll():
                print(_describe(event, port))
            error_text = str(watcher.last_error) if watcher.last_error else None
            if error_text and error_text != last_error_text:
                print(f"Cannot read the port list: {error_text}")
            last_error_text = error_text
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()