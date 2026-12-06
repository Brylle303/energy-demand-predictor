# interface.py — UI for the Neighborhood Energy Demand Predictor.
# CpE 3108 Project 2
#
# Run:  python interface.py
#
# Inputs, outputs, and the extrapolation chart. Validation and forecasting
# live in main.py. Accessibility follows WCAG 2.2 A/AA as applied to non-web
# software by WCAG2ICT where the Tk platform allows it.
#
# Keyboard:
#   Tab / Shift+Tab    move focus
#   Enter              predict (while in the Future time field)
#   Alt+P / Alt+C      predict / clear
#   Ctrl + / Ctrl -    enlarge / shrink text (100%-200%)
#   Ctrl 0             reset text size

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

import main
from plot import ExtrapolationPlot

# ---------------------------------------------------------------- palette
BG       = "#eef1f6"
CARD     = "#ffffff"
CARD_LINE = "#e2e6ee"
BORDER   = "#6b7280"
TEXT     = "#111827"
MUTED    = "#4b5563"
ACCENT   = "#0f766e"
ACCENT_D = "#0b5d57"
ERR      = "#b91c1c"
FOCUS_BG = "#f0fdfa"
FIELD    = "#fbfcfe"

BASE_SIZES = {
    "title": 16,
    "body": 10,
    "small": 9,
    "label": 9,
    "value": 26,
    "distance": 13,
    "mono": 10,
    "axis": 9,
}

BOLD = {"title", "label", "value"}

_MODIFIER_KEYS = {
    "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
    "Super_L", "Super_R", "Caps_Lock", "Num_Lock", "ISO_Level3_Shift",
}
_NAV_KEYS = {
    "Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next",
    "Tab", "ISO_Left_Tab", "Escape",
}


class EnergyPredictorApp:
    PLACEHOLDER = "Type readings here, one per line\ne.g.  1, 250"

    def __init__(self, root):
        self.root = root
        self.scale = 1.0
        self._status_wrap = 0
        self._caption_wrap = 0
        self._placeholder_on = False
        self.energy = tk.StringVar(value=main.ENERGY_UNITS[0])
        self.time_unit = tk.StringVar(value=main.TIME_UNITS[0])
        self.future_var = tk.StringVar(value="")
        self._make_fonts()
        self._style()
        self._build()
        self._bind_keys()
        self.clear()

    # ---------------------------------------------------------- fonts
    def _make_fonts(self):
        self.fonts = {}
        for key, size in BASE_SIZES.items():
            self.fonts[key] = tkfont.Font(
                family="Consolas" if key == "mono" else "Segoe UI",
                size=size,
                weight="bold" if key in BOLD else "normal",
            )

    # ---------------------------------------------------------- styling
    def _style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        listbox = "*TCombobox*Listbox"
        self.root.option_add(f"{listbox}.font", self.fonts["body"])
        self.root.option_add(f"{listbox}.background", "#ffffff")
        self.root.option_add(f"{listbox}.foreground", TEXT)
        self.root.option_add(f"{listbox}.selectBackground", ACCENT)
        self.root.option_add(f"{listbox}.selectForeground", "#ffffff")

        style.configure(
            "TEntry", padding=5, fieldbackground="#ffffff", foreground=TEXT,
            bordercolor=BORDER, lightcolor="#ffffff", darkcolor="#ffffff",
        )
        style.map(
            "TEntry",
            bordercolor=[("focus", ACCENT)],
            lightcolor=[("focus", ACCENT)],
            darkcolor=[("focus", ACCENT)],
            fieldbackground=[("focus", FOCUS_BG)],
        )
        style.configure(
            "TCombobox", padding=4, fieldbackground="#ffffff", foreground=TEXT,
            bordercolor=BORDER, lightcolor="#ffffff", darkcolor="#ffffff",
            arrowcolor=TEXT,
            selectbackground="#ffffff", selectforeground=TEXT,
        )
        style.map(
            "TCombobox",
            foreground=[("readonly", TEXT), ("disabled", MUTED)],
            fieldbackground=[
                ("focus", FOCUS_BG),
                ("readonly", "#ffffff"),
            ],
            selectbackground=[("readonly", "#ffffff")],
            selectforeground=[("readonly", TEXT)],
            bordercolor=[("focus", ACCENT)],
            lightcolor=[("focus", ACCENT)],
            darkcolor=[("focus", ACCENT)],
        )
        style.configure(
            "TButton", font=self.fonts["body"], padding=(14, 8),
            bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
            focuscolor=ACCENT, focusthickness=2,
            background="#ffffff", foreground=TEXT,
        )
        style.map(
            "TButton",
            bordercolor=[("focus", ACCENT)],
            lightcolor=[("focus", ACCENT)],
            darkcolor=[("focus", ACCENT)],
            background=[("active", "#f3f4f6")],
        )
        style.configure(
            "Accent.TButton", font=self.fonts["body"], padding=(16, 9),
            background=ACCENT, foreground="#ffffff",
            bordercolor=ACCENT, focuscolor="#ffffff", focusthickness=2,
        )
        style.map(
            "Accent.TButton",
            background=[("active", ACCENT_D), ("pressed", ACCENT_D)],
            foreground=[("disabled", "#d1d5db")],
        )

    def _card(self, parent):
        return tk.Frame(
            parent, bg=CARD, bd=0,
            highlightbackground=CARD_LINE, highlightthickness=1,
            padx=16, pady=14,
        )

    # ------------------------------------------------------------ layout
    def _build(self):
        self.root.configure(bg=BG)
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill="both", expand=True, padx=20, pady=18)

        tk.Label(
            outer, text="Neighborhood Energy Demand Predictor",
            font=self.fonts["title"], bg=BG, fg=TEXT, anchor="w",
        ).pack(fill="x", pady=(0, 14))

        body = tk.Frame(outer, bg=BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=0, minsize=360)
        body.columnconfigure(1, weight=1, minsize=480)
        body.rowconfigure(0, weight=1)

        left = self._card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        self._build_left(left)
        self._build_right(right)

    def _build_left(self, card):
        head = tk.Frame(card, bg=CARD)
        head.pack(fill="x")
        tk.Label(
            head, text="RECENT READINGS", font=self.fonts["label"],
            bg=CARD, fg=MUTED, anchor="w",
        ).pack(side="left")
        tk.Label(
            head, text="time, value per line", font=self.fonts["small"],
            bg=CARD, fg=MUTED, anchor="e",
        ).pack(side="right")

        self.readings_text = tk.Text(
            card, width=32, height=8, font=self.fonts["mono"], bg=FIELD, fg=TEXT,
            relief="flat", highlightthickness=2,
            highlightbackground=BORDER, highlightcolor=ACCENT,
            insertbackground=TEXT, padx=8, pady=6, undo=True, wrap="word",
            selectbackground="#cce7e3", selectforeground=TEXT,
        )
        self.readings_text.tag_configure("placeholder", foreground=MUTED)
        self.readings_text.pack(fill="both", expand=True, pady=(8, 10))
        self.readings_text.bind("<Tab>", self._event_tab_next)
        self.readings_text.bind("<Shift-Tab>", self._event_tab_prev)
        self.readings_text.bind("<ISO_Left_Tab>", self._event_tab_prev)
        self.readings_text.bind("<KeyPress>", self._placeholder_clear, add="+")
        self.readings_text.bind("<<Paste>>", self._placeholder_clear, add="+")
        self.readings_text.bind("<FocusOut>", self._placeholder_restore, add="+")

        units = tk.Frame(card, bg=CARD)
        units.pack(fill="x")
        tk.Label(
            units, text="Energy", font=self.fonts["small"], bg=CARD, fg=TEXT,
        ).pack(side="left")
        self.energy_box = ttk.Combobox(
            units, textvariable=self.energy, values=main.ENERGY_UNITS,
            width=5, state="readonly", font=self.fonts["body"],
        )
        self.energy_box.pack(side="left", padx=(6, 16))
        tk.Label(
            units, text="Time", font=self.fonts["small"], bg=CARD, fg=TEXT,
        ).pack(side="left")
        self.time_box = ttk.Combobox(
            units, textvariable=self.time_unit, values=main.TIME_UNITS,
            width=7, state="readonly", font=self.fonts["body"],
        )
        self.time_box.pack(side="left", padx=(6, 0))
        for box in (self.energy_box, self.time_box):
            box.bind("<<ComboboxSelected>>", self._on_unit_change)

        frow = tk.Frame(card, bg=CARD)
        frow.pack(fill="x", pady=(12, 0))
        tk.Label(
            frow, text="Future time", font=self.fonts["body"],
            bg=CARD, fg=TEXT,
        ).pack(side="left")
        self.future_entry = ttk.Entry(
            frow, textvariable=self.future_var, width=14,
            font=self.fonts["body"],
        )
        self.future_entry.pack(side="left", padx=(8, 0))
        self.future_entry.bind("<Return>", self._event_predict)

        brow = tk.Frame(card, bg=CARD)
        brow.pack(fill="x", pady=(12, 0))
        self.predict_btn = ttk.Button(
            brow, text="Predict demand", style="Accent.TButton",
            command=self.on_predict,
        )
        self.predict_btn.pack(side="left")
        self.clear_btn = ttk.Button(
            brow, text="Clear", command=self.clear,
        )
        self.clear_btn.pack(side="left", padx=(8, 0))

        self.status_lbl = tk.Label(
            card, text="", font=self.fonts["body"], bg=CARD, fg=ERR,
            anchor="w", justify="left", wraplength=300,
        )
        self.status_lbl.pack(fill="x", pady=(10, 0))
        card.bind("<Configure>", self._on_left_resize)

    def _build_right(self, parent):
        result = self._card(parent)
        result.grid(row=0, column=0, sticky="ew")
        graph = self._card(parent)
        graph.grid(row=1, column=0, sticky="nsew", pady=(14, 0))

        self._build_result(result)
        self._build_graph(graph)

    def _build_result(self, card):
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="x")
        inner.columnconfigure(0, weight=5, uniform="result")
        inner.columnconfigure(2, weight=3, uniform="result")

        predicted = tk.Frame(inner, bg=CARD)
        predicted.grid(row=0, column=0, sticky="nw")
        tk.Label(
            predicted, text="PREDICTED DEMAND", font=self.fonts["label"],
            bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x")
        value_row = tk.Frame(predicted, bg=CARD)
        value_row.pack(fill="x", pady=(2, 0))
        self.value_lbl = tk.Label(
            value_row, text="—", font=self.fonts["value"],
            bg=CARD, fg=ACCENT,
        )
        self.value_lbl.pack(side="left")
        self.unit_lbl = tk.Label(
            value_row, text="kWh", font=self.fonts["body"],
            bg=CARD, fg=MUTED,
        )
        self.unit_lbl.pack(side="left", anchor="s", padx=(6, 0), pady=(0, 5))

        ttk.Separator(inner, orient="vertical").grid(
            row=0, column=1, sticky="ns", padx=18,
        )

        distance = tk.Frame(inner, bg=CARD)
        distance.grid(row=0, column=2, sticky="new")
        self.distance_heading = tk.Label(
            distance, text="TIME AHEAD",
            font=self.fonts["label"], bg=CARD, fg=MUTED,
            anchor="w", justify="left",
        )
        self.distance_heading.pack(fill="x")
        self.distance_lbl = tk.Label(
            distance, text="—", font=self.fonts["distance"],
            bg=CARD, fg=TEXT, anchor="w", justify="left",
        )
        self.distance_lbl.pack(fill="x", pady=(2, 0))

    def _build_graph(self, card):
        tk.Label(
            card, text="EXTRAPOLATION GRAPH", font=self.fonts["label"],
            bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x")

        self.plot = ExtrapolationPlot(
            card, body_font=self.fonts["body"],
            axis_font=self.fonts["axis"], bg=CARD, height=240,
        )
        self.plot.pack(fill="both", expand=True, pady=(8, 6))

        self.caption_lbl = tk.Label(
            card, text="", font=self.fonts["small"], bg=CARD, fg=MUTED,
            anchor="w", justify="left", wraplength=480,
        )
        self.caption_lbl.pack(fill="x")
        card.bind("<Configure>", self._on_graph_resize)

    # ------------------------------------------------------------ keys
    def _bind_keys(self):
        for sequence in ("<Alt-p>", "<Alt-P>"):
            self.root.bind_all(sequence, self._event_predict)
        for sequence in ("<Alt-c>", "<Alt-C>"):
            self.root.bind_all(sequence, self._event_clear)
        for sequence in ("<Control-plus>", "<Control-equal>"):
            self.root.bind_all(sequence, self._event_zoom_in)
        self.root.bind_all("<Control-minus>", self._event_zoom_out)
        self.root.bind_all("<Control-Key-0>", self._event_zoom_reset)

    def _event_predict(self, _event=None):
        self.on_predict()
        return "break"

    def _event_tab_next(self, _event=None):
        nxt = self.readings_text.tk_focusNext()
        if nxt is not None:
            nxt.focus_set()
        return "break"

    def _event_tab_prev(self, _event=None):
        prev = self.readings_text.tk_focusPrev()
        if prev is not None:
            prev.focus_set()
        return "break"

    def _event_clear(self, _event=None):
        self.clear()
        return "break"

    def _event_zoom_in(self, _event=None):
        self._set_scale(self.scale + 0.1)
        return "break"

    def _event_zoom_out(self, _event=None):
        self._set_scale(self.scale - 0.1)
        return "break"

    def _event_zoom_reset(self, _event=None):
        self._set_scale(1.0)
        return "break"

    def _set_scale(self, value):
        value = max(1.0, min(2.0, round(value, 2)))
        if abs(value - self.scale) < 1e-9:
            return
        self.scale = value
        for key, base in BASE_SIZES.items():
            self.fonts[key].configure(size=max(8, int(round(base * value))))
        self.plot.set_fonts(self.fonts["body"], self.fonts["axis"])

        # Grow the window only when the larger text would otherwise clip.
        self.root.update_idletasks()
        current_w = self.root.winfo_width()
        current_h = self.root.winfo_height()
        need_w = min(self.root.winfo_reqwidth(),
                     self.root.winfo_screenwidth() - 40)
        need_h = min(self.root.winfo_reqheight(),
                     self.root.winfo_screenheight() - 80)
        if need_w > current_w or need_h > current_h:
            self.root.geometry(
                f"{max(current_w, need_w)}x{max(current_h, need_h)}"
            )
        # Do not let the window shrink below what the current text size needs.
        if value <= 1.0:
            self.root.minsize(920, 620)
        else:
            self.root.minsize(
                min(max(920, need_w), self.root.winfo_screenwidth() - 40),
                min(max(620, need_h), self.root.winfo_screenheight() - 80),
            )

    # --------------------------------------------------------- actions
    def on_predict(self):
        text = self._readings_value()
        if not text.strip():
            self._show_error("Enter at least two readings in the box on the left.")
            return
        try:
            readings = main.parse_readings_text(text)
        except main.EnergyPredictorError as exc:
            self._show_error(str(exc))
            return

        try:
            result = main.predict(
                readings,
                self.future_var.get().strip(),
                time_unit=self.time_unit.get(),
                energy_unit=self.energy.get(),
            )
        except main.EnergyPredictorError as exc:
            self._show_error(str(exc))
            return
        if not result["success"]:
            self._show_error(result["error"])
            return

        self._show_result(readings, result)

    # --------------------------------------------------- input placeholder
    def _readings_value(self):
        if self._placeholder_on:
            return ""
        return self.readings_text.get("1.0", "end-1c")

    def _set_placeholder(self):
        self.readings_text.delete("1.0", "end")
        self.readings_text.insert("1.0", self.PLACEHOLDER, "placeholder")
        self.readings_text.mark_set("insert", "1.0")
        self.readings_text.edit_reset()
        self._placeholder_on = True

    def _placeholder_clear(self, event=None):
        if not self._placeholder_on:
            return
        keysym = getattr(event, "keysym", "") or ""
        if keysym in _MODIFIER_KEYS or keysym in _NAV_KEYS:
            return
        self.readings_text.delete("1.0", "end")
        self.readings_text.edit_reset()
        self._placeholder_on = False

    def _placeholder_restore(self, _event=None):
        if self._placeholder_on:
            return
        if self.readings_text.get("1.0", "end-1c").strip():
            return
        self._set_placeholder()

    def clear(self):
        self.future_var.set("")
        self._set_placeholder()
        self._reset_outputs()
        self.status_lbl.config(text="")
        self.plot.clear()
        self.caption_lbl.config(text="")
        self.readings_text.focus_set()

    def _on_unit_change(self, _event=None):
        self._reset_outputs()
        self.status_lbl.config(text="")
        self.plot.clear()
        self.caption_lbl.config(text="")

    # --------------------------------------------------------- display
    def _show_result(self, readings, result):
        self.value_lbl.config(
            text=f"{result['predicted']:,.2f}", fg=ACCENT,
            font=self.fonts["value"],
        )
        self.unit_lbl.config(text=result["energy_unit"])
        self.distance_lbl.config(text=result["formatted_distance"], fg=TEXT)
        self.status_lbl.config(text="")

        ordered = sorted(readings, key=lambda pair: pair[0])
        self.plot.show(ordered, result)
        self.caption_lbl.config(text=self._caption_text(ordered, result))

    def _show_error(self, message):
        self._reset_outputs()
        self.status_lbl.config(text=f"Error: {message}", fg=ERR)
        self.plot.clear()
        self.caption_lbl.config(text="")
        if "future time" in message.lower():
            self.future_entry.focus_set()
        else:
            self.readings_text.focus_set()

    def _reset_outputs(self):
        self.value_lbl.config(
            text="No prediction", fg=MUTED, font=self.fonts["body"],
        )
        self.unit_lbl.config(text="")
        self.distance_lbl.config(text="—", fg=MUTED)

    def _caption_text(self, readings, result):
        unit = result["energy_unit"]
        time_unit = result["time_unit"]
        (t1, _), (t2, _) = result["details"]["points_used"]
        first, last = readings[0][0], readings[-1][0]
        return (
            f"Chart: {len(readings)} readings, t={first:g}–{last:g} {time_unit}. "
            f"Solid line through t={t1:g} and t={t2:g}; dotted line to "
            f"t={result['future_time']:g}. Diamond: "
            f"{result['predicted']:.2f} {unit}, "
            f"{result['formatted_distance']} from the latest reading."
        )

    # ---------------------------------------------------------- wrapping
    def _on_left_resize(self, event):
        wrap = max(200, event.width - 32)
        if wrap != self._status_wrap:
            self._status_wrap = wrap
            self.status_lbl.configure(wraplength=wrap)

    def _on_graph_resize(self, event):
        wrap = max(220, event.width - 32)
        if wrap != self._caption_wrap:
            self._caption_wrap = wrap
            self.caption_lbl.configure(wraplength=wrap)


def main_gui():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    root.title("Neighborhood Energy Demand Predictor")
    root.geometry("1100x720")
    root.minsize(920, 620)
    root.configure(bg=BG)
    app = EnergyPredictorApp(root)
    root.update_idletasks()
    try:
        root.state("zoomed")
    except tk.TclError:
        try:
            root.attributes("-zoomed", True)
        except tk.TclError:
            pass
    root.after(50, app.readings_text.focus_set)
    root.mainloop()


if __name__ == "__main__":
    main_gui()
