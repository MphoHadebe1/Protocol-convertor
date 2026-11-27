# Protocol monitor — project structure

A Python desktop monitor for the USB link between the PC and the protocol converter.

The app watches that one COM port. It shows whether the converter is connected, and whether bytes are moving on that link, as hex and readable text. It does not send messages. The converter’s other ports are out of scope.

## Stack

| Piece | Python choice | Job |
|---|---|---|
| Serial port | `pyserial` | List COM ports, open the port, read bytes |
| Window | `customtkinter` | Status bar, diagram, log, controls, counters |
| Diagram drawing | `Pillow` | Draws the boxes, line and moving light with smooth edges |
| Colours and type | `ui/theme.py` | One dark theme so every panel matches |
| Background read | `threading` | Read the port without freezing the window |
| Handoff to the window | `queue.Queue` | Carry events from the reader thread to the UI |
| Settings | `config.py` | Baud rate, 8N1, idle limit, timeout limit, how to recognise the converter |
| Saved logs | text or CSV in `logs/` | Export for a report |

Install `pyserial`, `customtkinter` and `Pillow` (Pillow draws the diagram with smooth edges). Plain `tkinter` draws the old grey bevelled Windows controls, so the window is built with CustomTkinter instead: flat surfaces, rounded corners, and Segoe UI.

## Look of the window

The first thing you see is a finished window, including when nothing is plugged in. Empty fields use a quiet placeholder (`—` or a short sentence). They do not appear as blank holes or error text.

| Choice | Value |
|---|---|
| Theme | Dark (deep slate, not black) |
| Window title | Protocol monitor |
| Starting size | 1100 × 720, minimum 960 × 640 |
| Page background | Deep slate `#0F1520` |
| Panels | Slate cards `#171F2E`, 12 px corner radius, 16 px padding, 12 px gap between cards |
| Labels | Segoe UI |
| Hex and log text | Consolas, so bytes line up. The log table is one size smaller (11) with 22 px rows and striped rows |
| Accent | Blue `#4C8DFF` for primary emphasis. Directions: cyan `#3CC8F0` to the PC, violet `#B48CFF` to the converter |
| Connected | Green `#34C77B` |
| Disconnected / Idle | Muted grey `#8A96AB` |
| Error | Red `#F0605D` |
| Timeout | Amber `#F2A03D` |

One small status pill, not a row of harsh lamps. The pill text is the connection word (Disconnected, Detected, Connected, Error) with a matching dot.

What you see on open, before any cable:

```
Protocol monitor                              9600 8N1
● Disconnected     —          —          Idle

        PC  —————  Converter
        Plug the converter into USB

   Time     Direction     Hex     Text     Length
              No data on this link yet

   Clear    Pause    Save log    Auto-scroll
   To PC 0    To converter 0    Last byte —
```

The log header is visible, and the middle of the card says “No data on this link yet.” The diagram is drawn in grey with a resting line, not a broken arrow. Port name and device name show `—` until a converter is detected. Buttons are solid, the same height, and coloured by purpose (Clear red, Pause amber, Save log green, Auto-scroll blue). A soft light runs along the line all the time, faint when disconnected. There is no send box, no neon, and no terminal-style black screen.

When the link connects, the same layout stays. The pill turns green, `—` becomes the COM port name and CH344, the line between the boxes turns green, and rows fill the log. The window does not jump to a different screen.

Default link settings: `9600 8N1` (9600 baud, 8 data bits, no parity, 1 stop bit). Both sides of the USB link must use the same settings.

## 1. Folder layout

```
protocol_monitor/
  STRUCTURE.md            this document
  main.py                 starts the app and wires the modules together
  config.py               baud, 8N1, time limits, how to match the converter
  requirements.txt        the packages to install
  build.bat               builds the Windows app and a zip to send
  models.py               shapes of a state, a message, and the counters
  port_watcher.py         plug, unplug, and which COM port is the converter
  serial_link.py          open, close, read bytes, report errors
  monitor_core.py         state, direction, counters, message splitting
  formatter.py            bytes -> hex string and readable text
  ui/
    theme.py              colours, fonts, spacing, corner radius
    app_window.py         builds the window and refreshes it from the queue
    status_bar.py
    diagram_panel.py
    log_table.py
    controls.py
    counters.py
  logs/                   saved log files from the running app
  report/                 the written report, kept apart from the code
    README.md             what each report subfolder is for
    report.md             the write-up
    figures/
      screenshots/        pictures of the window
      diagrams/           the PC–converter drawing
    evidence/             logs copied here when the write-up cites them
    references/           pages and notes you cite
  tests/
    test_formatter.py
    test_monitor_core.py
    fake_source.py        made-up bytes, no hardware required
  README.md               how to run, requirements, known limits
```

## 2. What each file does

| File | Responsibility |
|---|---|
| `main.py` | Creates config, watcher, serial link, core, and window. Starts the watcher thread and the UI loop. |
| `config.py` | Holds 9600, 8 data bits, no parity, 1 stop bit, the 50 ms message gap, the 1 s idle limit, the 5 s timeout, and how to find the converter: the CH344 USB IDs and which of its four channels to read (D by default), or a COM name. |
| `models.py` | Defines connection state, communication state, direction, one log row, and the counters. No behaviour. |
| `port_watcher.py` | Polls the COM port list. Emits Detected when the converter appears, including when it is already plugged in at startup. Emits lost when that port disappears. |
| `serial_link.py` | Opens and closes the matched COM port. Reads raw bytes on its own thread. Reports open failure, port busy, and port lost. |
| `monitor_core.py` | The only owner of state. Applies events, tags direction, groups bytes into messages, updates counters, and moves Idle / Active / Timeout. |
| `formatter.py` | Turns one chunk of bytes into a hex string and a readable string. |
| `ui/theme.py` | The only list of colours, fonts, and spacing. Every panel reads from here. |
| `ui/app_window.py` | Lays out the slate cards on the dark page. Every 50 ms, drains the queue and tells each panel to redraw from `monitor_core`. |
| `ui/status_bar.py` | Connection status, communication status, COM name, device name, `9600 8N1`. |
| `ui/diagram_panel.py` | Two boxes, PC and converter, and the line between them with a light that runs along it. |
| `ui/log_table.py` | One row per message: time, direction, hex, text, length. |
| `ui/controls.py` | Clear, Pause, Save log, Auto-scroll. |
| `ui/counters.py` | Bytes and messages each way, and seconds since the last byte. |
| `tests/fake_source.py` | Feeds made-up chunks into `monitor_core` so the UI can be built with no converter attached. |
| `logs/` | Files written by Save log. |
| `README.md` | Install step, how to start, default `9600 8N1`, and the USB-only scope. |

### Rules between files

- The UI displays what `monitor_core` publishes. It never opens a COM port.
- `serial_link` moves bytes and reports events. It never formats text or chooses a state.
- `monitor_core` is the only place that stores connection state, communication state, the log, and the counters.
- Modules talk by events: `port appeared`, `port opened`, `bytes received`, `port lost`, `timeout reached`.
- The reader thread never touches the window. It puts events on the queue. The window reads that queue on the UI thread.
- Colours and fonts live in `ui/theme.py`. Panels do not invent their own greys or fonts.

## 3. The link this app shows

```
[ PC ]  <==== USB / COM port ====>  [ Protocol converter ]
```

| Colour | Connection state |
|---|---|
| Grey | Disconnected |
| Green | Connected |
| Red | Error |

Detected is shown in the status bar while the port exists and is not open yet. The boxes stay grey until the port opens.

## 4. Data shapes (`models.py`)

| Model | Fields |
|---|---|
| Connection state | Disconnected, Detected, Connected, Error |
| Communication state | Idle, Active, Timeout |
| Direction | To PC, To converter, Both |
| Message record | Timestamp (millisecond), direction, raw bytes, hex text, readable text, length |
| Counters | Bytes to PC, bytes to converter, message count each way, seconds since last byte |
| Link settings | Baud rate, data bits, parity, stop bits, shown as `9600 8N1` |

### Direction on this USB link

| Direction | Meaning |
|---|---|
| To PC | Bytes read from the COM port. The converter sent them to the PC. |
| To converter | Bytes written to the COM port. This monitor does not write, so this stays at zero unless a later test write is added. |
| Both | Bytes read and bytes written inside the same short time window. |

### Readable text rules (`formatter.py`)

- Printable characters stay as characters. `48 65 6C 6C 6F` becomes `Hello`.
- `0x0D` becomes `<CR>`, `0x0A` becomes `<LF>`, `0x00` becomes `<NUL>`.
- Any other non-printable byte becomes `<0xHH>`.

## 5. What happens when

**Plug in.** `port_watcher` sees a COM port that matches the converter and emits Detected. `monitor_core` sets Detected and asks `serial_link` to open that port with the settings in `config`. A successful open becomes Connected. The status bar and the diagram update. If another program already owns the port, the state becomes Error and the status bar says the port is busy.

**Already plugged in at startup.** The first poll uses the same path as a new plug-in.

**Bytes arrive.** The reader thread puts `bytes received` on the queue. `monitor_core` stamps the time, tags direction To PC, asks `formatter` for hex and readable text, appends one log row, adds to the counters, sets communication state to Active, makes the light on the line run toward the PC, and resets the silence timer.

**Silence.** A timer inside `monitor_core` runs continuously. No bytes for 1 second: Active becomes Idle. No bytes for 5 seconds: the communication state becomes Timeout. The connection state stays Connected. Timeout means the USB link is open and quiet.

**Unplug or loss.** `port_watcher` or `serial_link` reports the port gone. Connection state becomes Error, then Disconnected. The diagram turns red, then grey. The log keeps its rows.

**Where one message ends.** Bytes that arrive with less than 50 ms between them, in the same direction, form one log row. A longer gap starts a new row. A row also closes at 512 bytes, so a continuous stream still splits into rows. The gap value lives in `config.py`.

## 6. What the window shows

| # | Element | Section | What it shows |
|---|---|---|---|
| 1 | Connection status | Status bar | Disconnected, Detected, Connected, or Error, with a colour light |
| 2 | Port name | Status bar | The COM port, for example COM3 |
| 3 | Device name | Status bar | Converter or chip name, for example CH344 |
| 4 | Link settings | Status bar | `9600 8N1` |
| 5 | Communication status | Status bar | Idle, Active, or Timeout |
| 6 | Connection diagram | Diagram | PC and converter as two boxes, a line between them |
| 7 | Direction arrow | Diagram | A light runs along the line all the time; with bytes moving it speeds up and shows the direction (cyan to the PC, violet to the converter, both lanes for Both) |
| 8 | Activity lights | Diagram | Brighten for about 0.8 s after bytes are seen in that direction |
| 9 | Message log | Log | One row per message |
| 10 | Timestamp | Log | Time the chunk was seen, to the millisecond |
| 11 | Direction | Log | To PC, To converter, or Both |
| 12 | Hex | Log | Bytes as hex, for example `48 65 6C 6C 6F` |
| 13 | Readable text | Log | Same bytes as text, with `<CR>`, `<LF>`, `<NUL>` |
| 14 | Length | Log | Number of bytes in the row |
| 15 | Controls | Controls | Clear, Pause, Save log, Auto-scroll |
| 16 | Counters | Footer | Bytes and messages each way, seconds since last byte |

There is no send box.

### What the controls do

- **Clear** empties the log and resets the counters.
- **Pause** freezes the table. Reading and counting continue.
- **Save log** writes the current rows into `logs/`.
- **Auto-scroll** keeps the newest row in view.

Cap the visible rows (1000 is enough). A fast stream must not freeze the window. Save log can still write the rows you keep.

## 7. Build order

The step-by-step list, with the check that must pass before the next file, is in `BUILD_ORDER.md`. The table below is the short version. Finish and check each step before the next one.

| Step | Build | Checkpoint |
|---|---|---|
| 1 | `models.py`, `config.py` | States exist and `9600 8N1` loads |
| 2 | `formatter.py` | `48 65 6C 6C 6F` becomes `Hello`; `0D 0A` becomes `<CR><LF>` |
| 3 | `tests/fake_source.py` | A script can push fake chunks |
| 4 | `monitor_core.py` | Fake data moves Idle to Active, tags To PC, counters rise, silence becomes Timeout |
| 5 | `port_watcher.py` | Plug and unplug emit Detected and lost, including “already plugged in” |
| 6 | `serial_link.py` | Opening the real COM port prints raw bytes |
| 7 | `ui/theme.py`, `ui/app_window.py` | Opening the app shows the finished empty window: pill, grey diagram, “No data on this link yet” |
| 8 | `ui/status_bar.py` | Live status, COM name, device, `9600 8N1`, Idle / Active / Timeout |
| 9 | `ui/log_table.py` | Rows show time, direction, hex, text, length |
| 10 | `ui/diagram_panel.py` | Two boxes and the line follow connection state and direction |
| 11 | `ui/counters.py`, `ui/controls.py` | Totals, Clear, Pause, Save, Auto-scroll |
| 12 | Edge cases | Unplug during data, port busy, fast data, start with the cable already in |

`main.py` starts at step 7 so you can look at the window before any serial code is attached. Steps 1 to 6 still run as small scripts. The empty window is checked on its own: it should look complete while Disconnected.

## 8. How to test before the hardware is final

1. Run steps 2 and 4 against `fake_source` only. No COM port required.
2. Swap `fake_source` for `serial_link` once the converter shows up as a COM port.
3. A loopback on the converter (its USB-side transmit tied to its USB-side receive, if the board allows it) makes bytes come back on the same COM port, so To PC can be seen with the converter and no second device.

## 9. Edge cases to handle in step 12

- Converter already plugged in when the app starts.
- Unplugged while bytes are arriving.
- COM port already open in another program.
- Very fast data: cap visible rows, keep the reader thread off the UI.
- Bytes that are not text: formatter still shows hex and `<0xHH>`.
- One message split across several reads: join them with the 50 ms gap.

## 10. Locked defaults

| Decision | Value |
|---|---|
| Language | Python |
| GUI | `customtkinter`, dark theme from `ui/theme.py` |
| Serial library | `pyserial` |
| Scope | USB / COM link between PC and converter |
| Who owns the port | This app opens it and only reads |
| Message split | 50 ms silence gap, or 512 bytes in one row |
| Idle | 1 second with no bytes |
| Timeout | 5 seconds with no bytes |
| Link settings | `9600 8N1` |
| Which port | The CH344 (USB `1A86:55D5`), channel D by default (`CONVERTER_CHANNEL`), or a COM name set in `config.py` |
| Visible log cap | 1000 rows |