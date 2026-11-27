"""
ui/app_window.py - The main window

Purpose:
    Draws the whole layout of the monitor and keeps it up to date from
    monitor_core. The window looks finished even with nothing connected.

What this file holds:
    - AppWindow, a 1100 x 720 dark window titled "Protocol monitor", with
      these areas from top to bottom (matching STRUCTURE.md):
        1. Status bar:   StatusBar (ui/status_bar.py), live since Step 9
        2. Diagram:      DiagramPanel (ui/diagram_panel.py), live since
                         Step 11: colours follow the connection, a
                         light runs along the line and shows the direction
        3. Message log:  LogTable (ui/log_table.py), live since Step 10;
                         shows "No data on this link yet" until a row arrives
        4. Controls:     Controls (ui/controls.py), live since Step 12: Clear,
                         Pause/Resume, Save log, Auto-scroll (each button
                         has its own colour, on the left of the footer)
        5. Counters:     CountersDisplay (ui/counters.py), live since Step 12:
                         bytes each way and the time since the last byte
                         (on the right of the footer)
    - The event queue: AppWindow registers one listener on monitor_core.
      The listener only puts (event, data) on a queue.Queue, so it is safe
      to be called from the reader or watcher thread. Every UI_POLL_MS the
      window (on the UI thread) calls core.tick(), drains the queue and
      redraws the panels that need it.

What this file does NOT do:
    It reads no port and keeps no log or counters of its own. It builds the
    buttons and the counters label; Controls and CountersDisplay make them
    work. Row events go to Controls, which knows whether the table is paused.
"""

import queue

import customtkinter as ctk

import config
from ui import theme
from ui.controls import Controls
from ui.counters import CountersDisplay
from ui.diagram_panel import DiagramPanel
from ui.log_table import LogTable
from ui.status_bar import StatusBar


class AppWindow(ctk.CTk):
    """The monitor window."""

    def __init__(self, core):
        """Build the window and start following the core.

        Args:
            core: the MonitorCore this window displays. The window only
                reads from it (and calls tick()); it never changes the
                connection or the data.
        """
        ctk.set_appearance_mode(theme.APPEARANCE_MODE)
        super().__init__(fg_color=theme.BG)

        self.core = core
        self._events = queue.Queue()
        core.add_listener(self._on_core_event)

        self.title(theme.WINDOW_TITLE)
        self.geometry(f"{theme.WINDOW_WIDTH}x{theme.WINDOW_HEIGHT}")
        self.minsize(theme.WINDOW_MIN_WIDTH, theme.WINDOW_MIN_HEIGHT)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)      # the log takes the spare height

        self._build_status_bar()
        self._build_diagram()
        self._build_log()
        self._build_footer()

        self._poll()

    # ----- core events -> UI thread -----

    def _on_core_event(self, name, data):
        """Listener for monitor_core. May run on any thread: queue only."""
        self._events.put((name, data))

    def _poll(self):
        """Every UI_POLL_MS: tick the core, drain the queue, redraw."""
        self.core.tick()
        events = []
        try:
            while True:
                events.append(self._events.get_nowait())
        except queue.Empty:
            pass
        for name, data in events:
            self._handle_event(name, data)
        self.counters.refresh()

        self.after(config.UI_POLL_MS, self._poll)

    def _handle_event(self, name, data):
        """Tell the right panel to redraw. Runs on the UI thread."""
        if name == "connection_state":
            self.status_bar.refresh(self.core)
            self.diagram.refresh(self.core)
        elif name == "comm_state":
            self.status_bar.refresh(self.core)
        elif name in ("row_added", "row_updated"):
            self.controls.handle_row_event(name, data)
            self.diagram.flash(data.direction)
        elif name == "cleared":
            self.controls.handle_cleared()      # counters follow on the next tick

    # ----- helpers -----

    def _card(self, parent, row, top=0, bottom=theme.GAP):
        card = ctk.CTkFrame(
            parent, fg_color=theme.SURFACE, border_width=1,
            border_color=theme.BORDER, corner_radius=theme.CARD_RADIUS)
        card.grid(row=row, column=0, sticky="nsew",
                  padx=theme.PAD, pady=(top, bottom))
        return card

    def _button(self, parent, text, colours, width=100):
        """A solid button. colours is a (normal, hover) pair from theme.py."""
        return ctk.CTkButton(
            parent, text=text, width=width, height=theme.BUTTON_HEIGHT,
            corner_radius=theme.BUTTON_RADIUS, fg_color=colours[0],
            hover_color=colours[1], text_color=theme.BUTTON_TEXT,
            border_width=0, font=theme.ui_font(bold=True))

    # ----- 1. status bar -----

    def _build_status_bar(self):
        self.status_bar = StatusBar(self)
        self.status_bar.grid(row=0, column=0, sticky="nsew",
                             padx=theme.PAD, pady=(theme.PAD, theme.GAP))
        self.status_bar.refresh(self.core)

    # ----- 2. diagram -----

    def _build_diagram(self):
        card = self._card(self, 1)
        card.columnconfigure(0, weight=1)
        self.diagram = DiagramPanel(card)
        self.diagram.grid(row=0, column=0, sticky="ew",
                          padx=theme.CARD_PAD, pady=theme.CARD_PAD // 2)
        self.diagram.refresh(self.core)

    # ----- 3. message log -----

    def _build_log(self):
        card = self._card(self, 2)
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        self.log_table = LogTable(card)
        self.log_table.grid(row=0, column=0, sticky="nsew",
                            padx=theme.CARD_PAD, pady=theme.CARD_PAD)
        self.log_table.reload(self.core.get_rows())

    # ----- 4. controls and 5. counters -----

    def _build_footer(self):
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew",
                    padx=theme.PAD, pady=(0, theme.PAD))

        footer.columnconfigure(1, weight=1)     # the counters take the rest

        buttons = ctk.CTkFrame(footer, fg_color="transparent")
        buttons.grid(row=0, column=0, sticky="w")
        self.clear_button = self._button(buttons, "Clear", theme.BTN_CLEAR)
        self.pause_button = self._button(buttons, "Pause", theme.BTN_PAUSE)
        self.save_button = self._button(
            buttons, "Save log", theme.BTN_SAVE, width=104)
        self.scroll_button = self._button(
            buttons, "Auto-scroll", theme.BTN_SCROLL_ON, width=150)
        for button in (self.clear_button, self.pause_button,
                       self.save_button, self.scroll_button):
            button.pack(side="left", padx=(0, 8))

        self.counters_label = ctk.CTkLabel(
            footer, anchor="e", text_color=theme.TEXT_MUTED,
            font=theme.ui_font(12),
            text="To PC 0        To converter 0        Last byte \u2014")
        self.counters_label.grid(row=0, column=1, sticky="e", padx=(16, 0))

        self.controls = Controls(
            core=self.core,
            log_table=self.log_table,
            clear_button=self.clear_button,
            pause_button=self.pause_button,
            save_button=self.save_button,
            scroll_button=self.scroll_button,
        )

        self.counters = CountersDisplay(
            core=self.core,
            label=self.counters_label,
        )

        self.counters.refresh()