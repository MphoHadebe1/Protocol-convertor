# Protocol monitor

A Python desktop app that watches the USB link between this PC and a CH344 protocol converter. It shows whether that converter is connected, and it shows every chunk of bytes on the link as hex and as readable text.

The app only reads. It does not send messages. It watches one channel of the converter (channel D by default). The converter's other ports are out of scope.

## Requirements

- Python 3
- The packages in `requirements.txt`: `pyserial`, `customtkinter` and `Pillow`

## Install

From the `protocol_monitor` folder:

```
pip install -r requirements.txt
```

## Run

Plug in the converter, then:

```
python main.py
```

The window is titled **Protocol monitor**. With nothing plugged in it shows Disconnected, port and device as —, `9600 8N1`, Idle, a grey PC and converter, and the line "No data on this link yet".

When the CH344 appears, the status moves to Detected and then Connected. The port name and the chip name CH344 replace the dashes. Bytes that arrive are listed in the log as **To PC**.

Close the window to stop. The COM port is closed on the way out.

## Link settings

The port opens at **9600 8N1**: 9600 baud, 8 data bits, no parity, 1 stop bit. Change these in `config.py` if the other side of the link uses a different speed. A wrong baud rate still shows Connected, and the bytes in the log will look like noise.

## Which port

The converter is a CH344 (USB vendor `0x1A86`, product `0x55D5`). It has four channels, A to D, and each one is its own COM port. `CONVERTER_CHANNEL` in `config.py` is `"D"`, so the app reads channel D. The channel is chosen by its USB position, so it still works if Windows gives the converter a new COM number.

Set `CONVERTER_COM_NAME` to a name such as `"COM5"` only when you want to force one specific port. That setting overrides the channel.

## What the window shows

| Area | What it shows |
|---|---|
| Status pill | Disconnected, Detected, Connected, or Error |
| Port and device | The COM name and CH344, or — when nothing is connected |
| Link settings | `9600 8N1` |
| Communication | Idle (open and quiet), Active (bytes just moved), or Timeout (nothing for 5 seconds) |
| Diagram | PC and the converter. Grey when disconnected, green when connected, red on error. A light runs along the line all the time and speeds up in the direction bytes move (cyan to the PC, violet to the converter) |
| Log | Time, direction, hex, readable text, and length. Non-printable bytes show as `<CR>`, `<LF>`, `<NUL>`, or `<0xHH>` |
| Controls | Clear, Pause, Save log, Auto-scroll |
| Counters | Bytes to the PC, bytes to the converter, and seconds since the last byte |

Clear empties the log and the counters. Pause freezes the table while reading continues. Save log writes a CSV into `logs/`. Auto-scroll keeps the newest row in view. The table keeps at most 1000 rows.

## Direction

| Direction | Meaning |
|---|---|
| To PC | Bytes read from the COM port |
| To converter | Bytes written to the COM port. This app does not write, so this stays at 0 |
| Both | Bytes both ways in the same short moment |

Chunks closer than 50 ms, and in the same direction, join one log row. A row also closes at 512 bytes so a continuous stream still splits into rows.

## Check without the window

From the `protocol_monitor` folder:

```
python tests/test_formatter.py
python tests/test_monitor_core.py
python port_watcher.py
python serial_link.py
```

The two tests need no converter. `port_watcher.py` prints Detected and Port lost as you plug and unplug. `serial_link.py` prints raw bytes from channel D. Stop those two with Ctrl+C.

`python serial_link.py --loopback` sends `Hello` once a second. That path is only for a wired TX-to-RX check. The monitor window itself never sends.

## Project files

| File | Role |
|---|---|
| `main.py` | Starts the window, the port watcher, and the serial link |
| `config.py` | Baud rate, timing, and which CH344 channel to open |
| `models.py` | The state names and the shape of one log row |
| `port_watcher.py` | Sees the converter appear and disappear |
| `serial_link.py` | Opens the COM port and reads bytes |
| `monitor_core.py` | Holds connection state, the log, and the counters |
| `formatter.py` | Turns bytes into hex and readable text |
| `ui/` | Theme, window, status bar, diagram, log, controls, counters |
| `logs/` | CSV files written by Save log |
| `tests/` | Formatter test, core test, and fake byte source |
| `report/` | The written report, kept apart from the code |

## Limits

- One program can own the COM port. If another program already has it open, the pill shows Error and the reason is printed in the terminal.
- Traffic is whatever arrives on the chosen channel. Bytes on the other three channels are not shown.
- To converter stays at 0 because this app only reads.

## Where the app is

The app is already built. It is in the `dist` folder of the project:

```
dist\Protocol Monitor\Protocol Monitor.exe
```

Double-click `Protocol Monitor.exe` to open it. Keep the exe inside its `Protocol Monitor` folder, because it will not start if it is moved out on its own.

To give the app to someone else, send `dist\Protocol Monitor.zip`. They unzip it and open `Protocol Monitor.exe`. Their PC also needs the CH344 USB driver, so the COM ports appear.

Save log writes its CSV files to a `logs` folder next to the exe.