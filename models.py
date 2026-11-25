"""
models.py - Names and data shapes for the protocol monitor

Purpose:
    Defines the words and the data shapes the whole app shares, so every
    file uses the same names for the same things.

What this file holds:
    - ConnectionState: Disconnected, Detected, Connected, Error
    - CommState: Idle, Active, Timeout
    - Direction: To PC, To converter, Both
    - MessageRecord: one row in the log (time, direction, bytes, hex, text, length)
    - Counters: running totals of bytes and messages per direction, and the
      time the last data arrived

What this file does NOT do:
    It makes no decisions, reads no port and draws nothing. Other files
    (monitor_core, serial_link, the ui) use these names.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ConnectionState(Enum):
    DISCONNECTED = "Disconnected"
    DETECTED = "Detected"
    CONNECTED = "Connected"
    ERROR = "Error"


class CommState(Enum):
    IDLE = "Idle"
    ACTIVE = "Active"
    TIMEOUT = "Timeout"


class Direction(Enum):
    TO_PC = "To PC"
    TO_CONVERTER = "To converter"
    BOTH = "Both"


@dataclass
class MessageRecord:
    """One row in the log."""
    timestamp: float          # seconds since the epoch
    direction: Direction
    raw: bytes
    hex_text: str             # e.g. "48 65 6C 6C 6F"
    text: str                 # e.g. "Hello"
    length: int               # number of bytes


@dataclass
class Counters:
    """Running totals shown in the footer."""
    bytes_to_pc: int = 0
    bytes_to_converter: int = 0
    messages_to_pc: int = 0
    messages_to_converter: int = 0
    last_data_time: Optional[float] = None   # None until the first chunk

    def reset(self):
        self.bytes_to_pc = 0
        self.bytes_to_converter = 0
        self.messages_to_pc = 0
        self.messages_to_converter = 0
        self.last_data_time = None