"""
tests/test_monitor_core.py - Checks that monitor_core.py follows the rules

Purpose:
    Pushes the made-up chunks from fake_source into MonitorCore and checks
    the states, direction, log rows and counters. It uses a fake clock, so
    the 1 second and 5 second silences are checked instantly instead of
    making you wait.

How to run (from the protocol_monitor folder):
    python -m tests.test_monitor_core
    or, if that import path fails:
    python tests/test_monitor_core.py

What this file does NOT do:
    It opens no window and uses no COM port or converter.
"""

import os
import sys

# Lets this file also run directly (python tests/test_monitor_core.py)
# by making the project folder importable.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import CommState, Direction  # noqa: E402
from monitor_core import MAX_ROW_BYTES, MonitorCore  # noqa: E402
from tests.fake_source import stream  # noqa: E402


class FakeClock:
    """A clock the test moves by hand."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def check(name, condition):
    assert condition, f"FAIL: {name}"
    print(f"PASS  {name}")


def run():
    chunks = list(stream())          # Hello, CR LF, zero byte, ...

    # 1. Before any bytes the state is Idle.
    clock = FakeClock()
    core = MonitorCore(clock=clock)
    check("1. Idle before any bytes", core.comm_state == CommState.IDLE)
    check("1. log starts empty", core.get_rows() == [])

    # 2. After a chunk: Active, To PC, one row, counter up.
    events = []
    core.add_listener(lambda name, data: events.append(name))
    core.on_bytes(chunks[0])                      # b"Hello"
    rows = core.get_rows()
    check("2. state is Active", core.comm_state == CommState.ACTIVE)
    check("2. direction is To PC", core.last_direction == Direction.TO_PC)
    check("2. log has one row", len(rows) == 1)
    check("2. row hex and text",
          rows[0].hex_text == "48 65 6C 6C 6F" and rows[0].text == "Hello")
    check("2. To PC bytes counted",
          core.counters.bytes_to_pc == 5 and core.counters.messages_to_pc == 1)
    check("2. To converter stays 0",
          core.counters.bytes_to_converter == 0)
    check("2. listeners were told",
          events == ["row_added", "comm_state"])

    # 3. After 1 second of silence: Idle.
    clock.advance(1.0)
    core.tick()
    check("3. Idle after 1 s of silence", core.comm_state == CommState.IDLE)

    # 4. After 5 seconds of silence: Timeout.
    clock.advance(4.0)
    core.tick()
    check("4. Timeout after 5 s of silence", core.comm_state == CommState.TIMEOUT)

    # New data brings it back to Active.
    core.on_bytes(chunks[3])                      # b"OK\r\n"
    check("4. new data makes it Active again",
          core.comm_state == CommState.ACTIVE)

    # 5. Chunks under 50 ms apart are one row; a longer gap starts a new row.
    clock = FakeClock()
    core = MonitorCore(clock=clock)
    core.on_bytes(chunks[0])                      # b"Hello"
    clock.advance(0.010)
    core.on_bytes(chunks[1])                      # b"\r\n"
    rows = core.get_rows()
    check("5. two close chunks make one row", len(rows) == 1)
    check("5. joined row holds both chunks",
          rows[0].raw == b"Hello\r\n" and rows[0].length == 7
          and rows[0].text == "Hello<CR><LF>")
    check("5. counters count bytes and one message",
          core.counters.bytes_to_pc == 7 and core.counters.messages_to_pc == 1)
    clock.advance(0.060)
    core.on_bytes(chunks[2])                      # b"\x00"
    check("5. a longer gap starts a second row", len(core.get_rows()) == 2)
    check("5. messages counted as 2", core.counters.messages_to_pc == 2)

    # Direction change always starts a new row.
    clock.advance(0.010)
    core.on_bytes(b"AT", Direction.TO_CONVERTER)
    check("6. a new direction starts a new row", len(core.get_rows()) == 3)
    check("6. To converter counted", core.counters.bytes_to_converter == 2)

    # A non-stop stream still gives separate rows.
    clock = FakeClock()
    core = MonitorCore(clock=clock)
    for _ in range(MAX_ROW_BYTES + 10):
        clock.advance(0.001)
        core.on_bytes(b"x")
    check("7. a non-stop stream is split into rows",
          len(core.get_rows()) == 2 and core.get_rows()[0].length == MAX_ROW_BYTES)

    # Clear empties the log and resets counters.
    core.clear()
    check("8. clear empties the log", core.get_rows() == [])
    check("8. clear resets counters", core.counters.bytes_to_pc == 0)

    print("\nAll checks passed.")


if __name__ == "__main__":
    run()