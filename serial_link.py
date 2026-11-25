"""
serial_link.py - Opens the converter's COM port and reads raw bytes

Purpose:
    The only file that touches the COM port. It opens the port found by
    port_watcher, reads whatever bytes arrive on a background thread, and
    reports them, exactly as received. It reports when the port is lost.

What this file holds:
    - SerialLink, with:
        open()                  opens the port using the settings in config.py
        start(on_bytes, on_lost) reads in the background;
                                 on_bytes(data) gets each chunk of raw bytes,
                                 on_lost(reason) is called once if the port
                                 disappears (cable pulled, converter reset)
        stop()                  stops reading and closes the port
        is_open, port_name      current state
        write(data)             ONLY for the --loopback self-test below; the
                                 monitor itself never sends anything
    - Errors: PortBusyError (another program has the port) and
      PortOpenError (any other reason the port could not be opened)

How to run it on its own (converter plugged in, from the protocol_monitor folder):
    python serial_link.py
    Prints the port and settings, then every chunk of bytes it receives.
    Press Ctrl+C to stop. Unplugging the cable prints "Port lost" and exits.

    Optional self-test with no second device: connect the converter's TX
    pin to its RX pin with a jumper wire, then run
        python serial_link.py --loopback
    It sends "Hello" once a second and you should see it come back.

What this file does NOT do:
    It does not format bytes, decide Idle or Active, or draw anything.
    monitor_core and the formatter do that with what this file hands over.
"""

import sys
import threading

import serial

import config
from port_watcher import PortWatcher

# How long one read waits for data. Short, so stop() reacts quickly.
READ_TIMEOUT_S = 0.1


class PortOpenError(Exception):
    """The port could not be opened."""


class PortBusyError(PortOpenError):
    """The port exists but another program is already using it."""


def _default_factory(port_name, **settings):
    """Create the real pyserial port. Tests pass a fake in its place."""
    return serial.Serial(port=port_name, **settings)


def _looks_busy(message):
    """Return True if an open error means another program holds the port."""
    text = message.lower()
    hints = ("access is denied", "permissionerror", "permission denied",
             "busy", "errno 16", "errno 13")
    return any(hint in text for hint in hints)


class SerialLink:
    """One open COM port and the thread that reads it."""

    def __init__(self, port_name, serial_factory=None):
        """Prepare a link. Nothing is opened until open() is called.

        Args:
            port_name: the COM port, e.g. "COM3".
            serial_factory: function that creates the port object. Defaults
                to pyserial; tests pass a fake one.
        """
        self.port_name = port_name
        self._factory = serial_factory or _default_factory
        self._serial = None
        self._stop = threading.Event()
        self._thread = None

    @property
    def is_open(self):
        """True while the port is open."""
        return self._serial is not None

    def open(self):
        """Open the port with the settings from config.py.

        Raises:
            PortBusyError: another program is using the port.
            PortOpenError: the port could not be opened for another reason.
        """
        if self._serial is not None:
            return
        try:
            self._serial = self._factory(
                self.port_name,
                baudrate=config.BAUD_RATE,
                bytesize=config.DATA_BITS,
                parity=config.PARITY,
                stopbits=config.STOP_BITS,
                timeout=READ_TIMEOUT_S,
            )
        except serial.SerialException as error:
            if _looks_busy(str(error)):
                raise PortBusyError(
                    f"{self.port_name} is busy. Another program is using it; "
                    "close that program and try again.") from error
            raise PortOpenError(
                f"Could not open {self.port_name}: {error}") from error
        except (OSError, ValueError) as error:
            raise PortOpenError(
                f"Could not open {self.port_name}: {error}") from error

    def start(self, on_bytes, on_lost):
        """Start reading on a background thread.

        Args:
            on_bytes: function taking one bytes chunk, called for each read.
            on_lost: function taking a reason string, called once if the
                port disappears. Not called after stop().

        Raises:
            RuntimeError: open() has not been called.
        """
        if self._serial is None:
            raise RuntimeError("Call open() before start().")
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._read_loop, args=(on_bytes, on_lost), daemon=True)
        self._thread.start()

    def _read_loop(self, on_bytes, on_lost):
        port = self._serial
        reason = None
        while not self._stop.is_set():
            try:
                data = port.read(port.in_waiting or 1)
            except (serial.SerialException, OSError) as error:
                reason = str(error) or error.__class__.__name__
                break
            if data:
                on_bytes(data)
        if reason is not None and not self._stop.is_set():
            self._close_port()
            on_lost(reason)

    def stop(self):
        """Stop reading and close the port. Safe to call more than once."""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)
        self._close_port()

    def _close_port(self):
        port, self._serial = self._serial, None
        if port is not None:
            try:
                port.close()
            except (serial.SerialException, OSError):
                pass    # already gone; nothing left to close

    def write(self, data):
        """Send bytes. Used only by the --loopback self-test.

        Args:
            data: the bytes to send.

        Raises:
            RuntimeError: the port is not open.
        """
        if self._serial is None:
            raise RuntimeError("The port is not open.")
        self._serial.write(data)


def main():
    """Open the converter's port and print every chunk of bytes received."""
    loopback = "--loopback" in sys.argv

    watcher = PortWatcher()
    watcher.poll()
    found = watcher.current
    if found is None:
        print("No converter found. Plug it in and run this again.")
        return

    link = SerialLink(found.port_name)
    try:
        link.open()
    except PortBusyError as error:
        print(f"Port busy: {error}")
        return
    except PortOpenError as error:
        print(error)
        return

    print(f"Port opened: {found.port_name} ({found.device_name}) "
          f"{config.settings_label()}")

    lost = threading.Event()

    def on_bytes(data):
        print(f"Received {len(data)} byte(s): {data!r}")

    def on_lost(reason):
        print(f"Port lost: {reason}")
        lost.set()

    link.start(on_bytes, on_lost)
    print("Reading... press Ctrl+C to stop."
          + (" Sending Hello once a second (--loopback)." if loopback else ""))

    try:
        while not lost.wait(1.0):
            if loopback:
                try:
                    link.write(b"Hello")
                except (RuntimeError, serial.SerialException, OSError):
                    pass    # the reading thread reports the loss
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        link.stop()


if __name__ == "__main__":
    main()