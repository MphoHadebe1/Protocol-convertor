"""
ui/app_window.py - The main window, drawn empty

Purpose:
    Draws the whole layout of the monitor with nothing connected yet, so
    the window already looks finished before any data exists. Later steps
    fill the same places with live information.

What this file holds:
    - AppWindow, a 1100 x 720 light window titled "Protocol monitor", with
      these areas from top to bottom (matching STRUCTURE.md):
        1. Status bar:   title and the link settings (9600 8N1), then the
                         Disconnected pill, Port, Device and Communication
        2. Diagram:      grey PC and Converter boxes joined by a resting
                         line, with "Plug the converter into USB"
        3. Message log:  the headers Time, Direction, Hex, Text, Length and
                         the sentence "No data on this link yet"
        4. Controls:     Clear, Pause, Save log, Auto-scroll
        5. Counters:     To PC 0, To converter 0, Last byte -

What this file does NOT do:
    It reads no port and listens to nothing. The buttons are not wired
    yet. Steps 9 to 12 connect each area to monitor_core.
"""

import tkinter as tk

import customtkinter as ctk

import config
from ui import theme
from models import CommState, ConnectionState

# Diagram sizes (pixels)
BOX_W = 150
BOX_H = 72
DIAGRAM_H = 180

# Log table columns: (title, minimum width, weight)
LOG_COLUMNS = [
    ("Time", 140, 0),
    ("Direction", 130, 0),
    ("Hex", 200, 3),
    ("Text", 160, 2),
    ("Length", 80, 0),
]


class AppWindow(ctk.CTk):
    """The monitor window."""

    def __init__(self):
        """Build the empty window. Call mainloop() to show it."""
        ctk.set_appearance_mode(theme.APPEARANCE_MODE)
        super().__init__(fg_color=theme.BG)

        self.title(theme.WINDOW_TITLE)
        self.geometry(f"{theme.WINDOW_WIDTH}x{theme.WINDOW_HEIGHT}")
        self.minsize(theme.WINDOW_MIN_WIDTH, theme.WINDOW_MIN_HEIGHT)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)      # the log takes the spare height

        self._build_status_bar()
        self._build_diagram()
        self._build_log()
        self._build_footer()

    # ----- helpers -----

    def _card(self, parent, row, top=0, bottom=theme.GAP):
        card = ctk.CTkFrame(
            parent, fg_color=theme.SURFACE, border_width=1,
            border_color=theme.BORDER, corner_radius=theme.CARD_RADIUS)
        card.grid(row=row, column=0, sticky="nsew",
                  padx=theme.PAD, pady=(top, bottom))
        return card

    def _button(self, parent, text):
        return ctk.CTkButton(
            parent, text=text, width=110, height=theme.BUTTON_HEIGHT,
            corner_radius=theme.BUTTON_RADIUS, fg_color=theme.SURFACE,
            hover_color=theme.BUTTON_HOVER, text_color=theme.TEXT,
            border_width=1, border_color=theme.BORDER,
            font=theme.ui_font())

    # ----- 1. status bar -----

    def _build_status_bar(self):
        card = self._card(self, 0, top=theme.PAD)
        card.columnconfigure(0, weight=1)

        # first line: title on the left, link settings on the right
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew",
                 padx=theme.CARD_PAD, pady=(theme.CARD_PAD, 6))
        top.columnconfigure(0, weight=1)
        ctk.CTkLabel(
            top, text=theme.WINDOW_TITLE, text_color=theme.TEXT, anchor="w",
            font=theme.ui_font(theme.SIZE_LARGE, bold=True)
        ).grid(row=0, column=0, sticky="w")
        self.link_value = ctk.CTkLabel(
            top, text=config.settings_label(), text_color=theme.TEXT_MUTED,
            anchor="e", font=theme.mono_font(theme.SIZE_BODY, bold=True))
        self.link_value.grid(row=0, column=1, sticky="e")

        # second line: pill, port, device, communication
        fields = ctk.CTkFrame(card, fg_color="transparent")
        fields.grid(row=1, column=0, sticky="ew",
                    padx=theme.CARD_PAD, pady=(0, theme.CARD_PAD))
        fields.columnconfigure(2, weight=1)     # the device name gets the room

        bg, fg = theme.PILL_COLORS[ConnectionState.DISCONNECTED]
        self.pill = ctk.CTkLabel(
            fields, text=f"\u25CF  {ConnectionState.DISCONNECTED.value}",
            width=150, height=32, corner_radius=16, fg_color=bg,
            text_color=fg, font=theme.ui_font(theme.SIZE_BODY, bold=True))
        self.pill.grid(row=0, column=0, sticky="w", padx=(0, 28))

        self.port_value = self._field(fields, 1, "Port", "\u2014")
        self.device_value = self._field(fields, 2, "Device", "\u2014")
        self.comm_value = self._field(
            fields, 3, "Communication", CommState.IDLE.value)
        self.comm_value.configure(text_color=theme.COMM_COLORS[CommState.IDLE])

    def _field(self, parent, column, caption, value):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=0, column=column, sticky="w", padx=(0, 28))
        ctk.CTkLabel(
            box, text=caption, text_color=theme.TEXT_MUTED, anchor="w",
            font=theme.ui_font(theme.SIZE_SMALL)).pack(anchor="w")
        label = ctk.CTkLabel(
            box, text=value, text_color=theme.TEXT, anchor="w",
            font=theme.ui_font(theme.SIZE_BODY, bold=True))
        label.pack(anchor="w")
        return label

    # ----- 2. diagram -----

    def _build_diagram(self):
        card = self._card(self, 1)
        card.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            card, height=DIAGRAM_H, bg=theme.SURFACE, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="ew",
                         padx=theme.CARD_PAD, pady=theme.CARD_PAD // 2)
        self.canvas.bind("<Configure>", lambda event: self._draw_diagram())

    @staticmethod
    def _rounded_rect(canvas, x1, y1, x2, y2, r, **options):
        points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
                  x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
                  x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return canvas.create_polygon(points, smooth=True, **options)

    def _draw_diagram(self):
        """Draw the grey PC and Converter boxes with a resting line."""
        canvas = self.canvas
        canvas.delete("all")
        width = canvas.winfo_width()
        if width < 100:
            return

        middle = width / 2
        offset = max(BOX_W / 2 + 90, min(230, (width - 80) / 2 - BOX_W / 2))
        left, right = middle - offset, middle + offset
        line_y = 70

        canvas.create_line(
            left + BOX_W / 2, line_y, right - BOX_W / 2, line_y,
            fill=theme.LINE_REST, width=4, capstyle=tk.ROUND)

        for centre, name in ((left, "PC"), (right, "Converter")):
            self._rounded_rect(
                canvas, centre - BOX_W / 2, line_y - BOX_H / 2,
                centre + BOX_W / 2, line_y + BOX_H / 2, 14,
                fill=theme.BOX_FILL, outline=theme.BOX_OUTLINE, width=1)
            canvas.create_text(
                centre, line_y, text=name, fill=theme.TEXT_MUTED,
                font=theme.ui_font(theme.SIZE_LARGE, bold=True))

        canvas.create_text(
            middle, line_y + BOX_H / 2 + 30,
            text="Plug the converter into USB", fill=theme.TEXT_MUTED,
            font=theme.ui_font(14))

    # ----- 3. message log -----

    def _build_log(self):
        card = self._card(self, 2)
        card.columnconfigure(0, weight=1)
        card.rowconfigure(2, weight=1)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew",
                    padx=theme.CARD_PAD, pady=(theme.CARD_PAD, 0))
        for index, (title, minimum, weight) in enumerate(LOG_COLUMNS):
            header.columnconfigure(index, minsize=minimum, weight=weight)
            ctk.CTkLabel(
                header, text=title, anchor="w", text_color=theme.TEXT_MUTED,
                font=theme.ui_font(theme.SIZE_SMALL, bold=True)
            ).grid(row=0, column=index, sticky="w", padx=(0, 8))

        ctk.CTkFrame(card, height=1, fg_color=theme.BORDER).grid(
            row=1, column=0, sticky="ew", padx=theme.CARD_PAD, pady=(6, 0))

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew",
                  padx=theme.CARD_PAD, pady=theme.CARD_PAD)

        empty = ctk.CTkFrame(body, fg_color="transparent")
        empty.place(relx=0.5, rely=0.5, anchor="center")
        self.empty_title = ctk.CTkLabel(
            empty, text="No data on this link yet",
            text_color=theme.TEXT_MUTED,
            font=theme.ui_font(theme.SIZE_LARGE, bold=True))
        self.empty_title.pack()
        ctk.CTkLabel(
            empty, text="Bytes appear here as soon as the PC and the "
                        "converter start talking.",
            text_color=theme.TEXT_FAINT, font=theme.ui_font(12)
        ).pack(pady=(4, 0))

    # ----- 4. controls and 5. counters -----

    def _build_footer(self):
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew",
                    padx=theme.PAD, pady=(0, theme.PAD))

        buttons = ctk.CTkFrame(footer, fg_color="transparent")
        buttons.grid(row=0, column=0, sticky="w")
        self.clear_button = self._button(buttons, "Clear")
        self.pause_button = self._button(buttons, "Pause")
        self.save_button = self._button(buttons, "Save log")
        self.scroll_button = self._button(buttons, "Auto-scroll")
        for button in (self.clear_button, self.pause_button,
                       self.save_button, self.scroll_button):
            button.pack(side="left", padx=(0, 8))

        self.counters_label = ctk.CTkLabel(
            footer, anchor="w", text_color=theme.TEXT_MUTED,
            font=theme.ui_font(12),
            text="To PC 0        To converter 0        Last byte \u2014")
        self.counters_label.grid(row=1, column=0, sticky="w", pady=(10, 0))