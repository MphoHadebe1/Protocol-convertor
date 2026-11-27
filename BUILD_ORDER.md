# Build order

Follow this from top to bottom. Make only the files in the current step. Run the check. Stop until that check passes, then start the next step.

`STRUCTURE.md` says what each file is for. This file says when to create it.

Already in the folder, leave them as they are:

- `STRUCTURE.md`
- `BUILD_ORDER.md`
- `report/` (the write-up; you fill it in at the last step)

Work in the `protocol_monitor` folder. In VS Code, open a terminal with **Terminal → New Terminal** and stay in that folder for every check.

## Step 1 — Install

**Make:** `requirements.txt`

It lists three packages: `pyserial`, `customtkinter` and `Pillow`.

**Stop and check**

```
pip install -r requirements.txt
```

Pass: the install finishes, and both packages are listed. The window code comes later, so nothing opens yet.

## Step 2 — Settings and states

**Make:** `config.py`, `models.py`

`config.py` holds `9600`, 8 data bits, no parity, 1 stop bit, a 50 ms message gap, a 1 second idle limit, a 5 second timeout, and how to recognise the converter (FT232R, or a COM name).

`models.py` holds the names only: connection state (Disconnected, Detected, Connected, Error), communication state (Idle, Active, Timeout), direction (To PC, To converter, Both), one message record, and the counters.

**Stop and check**

Run a short Python command that loads both files and prints the baud rate, `8N1`, and the state names.

Pass: you see `9600`, `8N1`, and every state name above. No window. No COM port.

## Step 3 — Formatter

**Make:** `formatter.py`, `tests/test_formatter.py`

The formatter turns bytes into hex and readable text. The test feeds it known bytes.

**Stop and check**

```
python -m tests.test_formatter
```

If that import path fails, run the test file directly:

```
python tests/test_formatter.py
```

Pass:

| Bytes | Hex | Text |
|---|---|---|
| Hello | `48 65 6C 6C 6F` | `Hello` |
| CR LF | `0D 0A` | `<CR><LF>` |
| A zero byte | `00` | `<NUL>` |

## Step 4 — Fake bytes

**Make:** `tests/fake_source.py`

This produces made-up chunks and can pause between them. No converter, no COM port.

**Stop and check**

Run `tests/fake_source.py`.

Pass: the terminal prints a few chunks, including the Hello bytes from step 3, then the script ends.

## Step 5 — Monitor core

**Make:** `monitor_core.py`, `tests/test_monitor_core.py`

The core is the only place that stores state. The test pushes chunks from `fake_source` into it.

**Stop and check**

Run `tests/test_monitor_core.py`.

Pass, in this order:

1. Before any bytes, communication state is Idle.
2. After a chunk, state is Active, direction is To PC, the log has one row, and the To PC counter has increased.
3. After 1 second of silence, state is Idle and the connection is still not involved (this test has no port).
4. After 5 seconds of silence, communication state is Timeout.
5. Two chunks less than 50 ms apart become one row. A longer gap starts a second row.

## Step 6 — Port watcher

**Make:** `port_watcher.py`

It only watches the COM list. It does not read bytes.

**Stop and check**

Run it and leave it running.

1. Start with the converter unplugged. Pass: it prints Disconnected, or stays quiet if you only print changes.
2. Plug the converter in. Pass: it prints Detected and the COM name.
3. Unplug it. Pass: it prints that the port was lost.
4. Plug it in first, then start the script. Pass: it prints Detected without you having to replug.

Stop the script before step 7.

## Step 7 — Serial link

**Make:** `serial_link.py`

It opens the COM port from step 6 and reads raw bytes. It does not format them and it does not decide Idle or Active.

**Stop and check**

Run it with the converter plugged in.

Pass: it prints that the port opened (the COM name and `9600 8N1`). If the converter sends bytes, those bytes print as raw values. Unplug the cable. Pass: it reports the port lost and exits cleanly.

If another program already has the port, pass for the error path: it reports that the port is busy and does not crash.

## Step 8 — Empty window

**Make:** `ui/theme.py`, `ui/app_window.py`, `main.py`

`theme.py` holds the colours, Segoe UI, Consolas, and the spacing from `STRUCTURE.md`. `app_window.py` draws the empty layout. `main.py` only opens that window. Do not connect the port yet.

**Stop and check**

```
python main.py
```

Pass: one dark window, 1100 × 720, title **Protocol monitor**. You see a Disconnected pill, port and device as `—`, `9600 8N1`, Idle, a grey PC and converter with “Plug the converter into USB”, the log header, the sentence “No data on this link yet”, and the four buttons. Close the window. It should look finished, not like a blank form.

Do not start step 9 until this window looks right.

## Step 9 — Status bar

**Make:** `ui/status_bar.py`

Wire it into `app_window.py`. `main.py` may now start the port watcher and the serial link, and hand events to the core.

**Stop and check**

Open the app.

1. Unplugged. Pass: Disconnected, `—`, Idle.
2. Plug in. Pass: the pill moves to Detected, then Connected. The COM name and the chip name replace `—`. Settings stay `9600 8N1`.
3. Unplug. Pass: Error, then Disconnected, and the names return to `—`.

The log can still say “No data on this link yet.”

## Step 10 — Log table

**Make:** `ui/log_table.py`

Wire it into the window. Rows come from the core.

**Stop and check**

With the converter connected and bytes arriving, each chunk is one row: time to the millisecond, direction To PC, hex, readable text, length. A carriage return shows as `<CR>`, not as a blank. If nothing is sending, use the fake source once to confirm a row appears, then go back to the real port.

## Step 11 — Diagram

**Make:** `ui/diagram_panel.py`

**Stop and check**

1. Disconnected: both boxes grey, resting line, “Plug the converter into USB”.
2. Connected: boxes and line green.
3. Bytes toward the PC: the arrow lights toward the PC, then rests.
4. Error: the diagram turns red, then grey after the port is gone.

The layout stays the same window as step 8.

## Step 12 — Counters and controls

**Make:** `ui/counters.py`, `ui/controls.py`

**Stop and check**

| Control | Pass |
|---|---|
| Counters | To PC increases when a row appears. To converter stays 0. “Last byte” shows the seconds since the last chunk |
| Pause | The table stops moving. A new chunk still increases the counter. Resume shows the rows that arrived during the pause |
| Auto-scroll | The newest row stays in view. Turning it off leaves the scroll where you put it |
| Clear | Rows disappear and counters return to zero. The connection pill does not change |
| Save log | A file appears in `logs/` with the rows you had |

## Step 13 — Edge cases

**Make:** no new files. Adjust the files that already own the behaviour.

**Stop and check each one before the next**

| Check | Pass |
|---|---|
| Cable already in when the app starts | Opens as Connected without replugging |
| Unplug while bytes are arriving | Error, then Disconnected. The log rows remain |
| Port already open in another program | Error says the port is busy. The app stays open |
| A fast stream | The window still moves. The table shows at most 1000 rows |
| Bytes that are not text | Hex is shown and the text uses `<0xHH>` |
| Pieces of one message | Chunks under 50 ms apart are one row |

## Step 14 — How to run

**Make:** `README.md` in `protocol_monitor` (the project root, not inside `report/`).

Write three things: how to install from `requirements.txt`, how to start with `python main.py`, and that the app only watches the USB link between the PC and the converter.

**Stop and check**

Follow the README yourself from a new terminal. Pass: the window opens using only those steps.

## Step 15 — Report

**Edit:** `report/report.md`

**Add files only as the sections need them**

- Pictures of the window go in `report/figures/screenshots/`
- The PC–converter drawing goes in `report/figures/diagrams/`
- A log you discuss gets copied from `logs/` into `report/evidence/`

**Stop and check**

Every heading in `report/report.md` has a paragraph. Each picture and log mentioned in the text is in the matching folder.

## File order on one page

| Step | Files you make | Stop when |
|---|---|---|
| 1 | `requirements.txt` | Both packages install |
| 2 | `config.py`, `models.py` | `9600` and `8N1` print |
| 3 | `formatter.py`, `tests/test_formatter.py` | Hello and `<CR><LF>` pass |
| 4 | `tests/fake_source.py` | Fake chunks print |
| 5 | `monitor_core.py`, `tests/test_monitor_core.py` | Idle, Active, Timeout and one-row grouping pass |
| 6 | `port_watcher.py` | Plug, unplug, and already-plugged-in print the right event |
| 7 | `serial_link.py` | The COM port opens and raw bytes or a lost port are reported |
| 8 | `ui/theme.py`, `ui/app_window.py`, `main.py` | The empty window looks finished |
| 9 | `ui/status_bar.py` | Plug and unplug update the pill and the COM name |
| 10 | `ui/log_table.py` | A row shows time, direction, hex, text, and length |
| 11 | `ui/diagram_panel.py` | Grey, green, and red follow the link |
| 12 | `ui/counters.py`, `ui/controls.py` | Clear, Pause, Save, and Auto-scroll behave as the table above |
| 13 | none | The six edge cases pass |
| 14 | `README.md` | The app starts from the README alone |
| 15 | `report/report.md` and the figure files | The write-up matches the running app |
