# interface.py — UI for the Neighborhood Energy Demand Predictor.
# CpE 3108 Project 2
#
# Run:  python interface.py
#
# Inputs and outputs follow the project brief; validation and forecasting
# live in main.py.

import tkinter as tk
from tkinter import ttk

import main

# ---------------------------------------------------------------- palette
BG       = "#eef1f6"
CARD     = "#ffffff"
LINE     = "#e2e6ee"
TEXT     = "#111827"
MUTED    = "#6b7280"
ACCENT   = "#0f766e"
ACCENT_D = "#0b5d57"
ERR      = "#b91c1c"


class EnergyPredictorApp:
    SAMPLE = "1, 250\n2, 262\n3, 280\n4, 301"

    def __init__(self, root):
        self.root = root
        self.energy = tk.StringVar(value=main.ENERGY_UNITS[0])
        self.time_unit = tk.StringVar(value=main.TIME_UNITS[0])
        self.future_var = tk.StringVar(value="6")
        self._style()
        self._build()
        self._prefill()

    # ---------------------------------------------------------- styling
    def _style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TEntry", padding=4, fieldbackground="#ffffff")
        style.configure("TButton", font=("Segoe UI", 9), padding=(12, 7))
        style.configure(
            "Accent.TButton",
            font=("Segoe UI Semibold", 10),
            padding=(16, 8),
            background=ACCENT,
            foreground="#ffffff",
            borderwidth=0,
        )
        style.map(
            "Accent.TButton",
            background=[("active", ACCENT_D), ("pressed", ACCENT_D)],
        )

    def _card(self, parent):
        return tk.Frame(
            parent, bg=CARD, bd=0,
            highlightbackground=LINE, highlightthickness=1,
            padx=16, pady=14,
        )

    # ------------------------------------------------------------ layout
    def _build(self):
        self.root.configure(bg=BG)
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill="both", expand=True, padx=20, pady=18)

        tk.Label(
            outer, text="Neighborhood Energy Demand Predictor",
            font=("Segoe UI Semibold", 16), bg=BG, fg=TEXT, anchor="w",
        ).pack(fill="x", pady=(0, 14))

        body = tk.Frame(outer, bg=BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3, minsize=440)
        body.columnconfigure(1, weight=2, minsize=300)
        body.rowconfigure(0, weight=1)

        left = self._card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        right = self._card(body)
        right.grid(row=0, column=1, sticky="nsew")

        self._build_left(left)
        self._build_right(right)

    def _build_left(self, card):
        row = tk.Frame(card, bg=CARD)
        row.pack(fill="x")
        tk.Label(
            row, text="RECENT READINGS",
            font=("Segoe UI Semibold", 9), bg=CARD, fg=MUTED,
        ).pack(side="left")

        units = tk.Frame(row, bg=CARD)
        units.pack(side="right")
        tk.Label(
            units, text="Energy", font=("Segoe UI", 8), bg=CARD, fg=MUTED,
        ).grid(row=0, column=0)
        self.energy_box = ttk.Combobox(
            units, textvariable=self.energy, values=main.ENERGY_UNITS,
            width=5, state="readonly",
        )
        self.energy_box.grid(row=0, column=1, padx=(4, 10))
        tk.Label(
            units, text="Time", font=("Segoe UI", 8), bg=CARD, fg=MUTED,
        ).grid(row=0, column=2)
        self.time_box = ttk.Combobox(
            units, textvariable=self.time_unit, values=main.TIME_UNITS,
            width=6, state="readonly",
        )
        self.time_box.grid(row=0, column=3, padx=(4, 0))
        for box in (self.energy_box, self.time_box):
            box.bind("<<ComboboxSelected>>", self._on_unit_change)

        self.readings_text = tk.Text(
            card, height=9, font=("Consolas", 10), bg="#fbfcfe", fg=TEXT,
            relief="flat", highlightthickness=1,
            highlightbackground=LINE, highlightcolor=ACCENT,
            insertbackground=TEXT, padx=10, pady=8, undo=True,
        )
        self.readings_text.pack(fill="both", expand=True, pady=(8, 0))

        frow = tk.Frame(card, bg=CARD)
        frow.pack(fill="x", pady=(12, 0))
        tk.Label(
            frow, text="Future time", font=("Segoe UI", 9),
            bg=CARD, fg=TEXT,
        ).pack(side="left")
        self.future_entry = ttk.Entry(
            frow, textvariable=self.future_var, width=18,
        )
        self.future_entry.pack(side="left", padx=(8, 0))
        self.future_entry.bind("<Return>", lambda _e: self.on_predict())

        brow = tk.Frame(card, bg=CARD)
        brow.pack(fill="x", pady=(12, 0))
        ttk.Button(
            brow, text="Predict demand",
            style="Accent.TButton", command=self.on_predict,
        ).pack(side="left")
        ttk.Button(
            brow, text="Clear", command=self.clear,
        ).pack(side="left", padx=(8, 0))

    def _build_right(self, card):
        tk.Label(
            card, text="PREDICTED DEMAND",
            font=("Segoe UI Semibold", 9), bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x")

        num = tk.Frame(card, bg=CARD)
        num.pack(fill="x", pady=(4, 0))
        self.value_lbl = tk.Label(
            num, text="—", font=("Segoe UI Semibold", 30),
            bg=CARD, fg=ACCENT,
        )
        self.value_lbl.pack(side="left")
        self.unit_lbl = tk.Label(
            num, text="kWh", font=("Segoe UI", 11), bg=CARD, fg=MUTED,
        )
        self.unit_lbl.pack(side="left", anchor="s", padx=(6, 0), pady=(0, 8))

        ttk.Separator(card, orient="horizontal").pack(fill="x", pady=12)

        tk.Label(
            card, text="DISTANCE FROM LATEST READING",
            font=("Segoe UI Semibold", 8), bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x")
        self.distance_out = tk.Label(
            card, text="—", font=("Segoe UI", 11), bg=CARD, fg=TEXT,
            anchor="w", justify="left", wraplength=280,
        )
        self.distance_out.pack(fill="x", pady=(2, 0))

        self.status_lbl = tk.Label(
            card, text="", font=("Segoe UI", 9), bg=CARD, fg=MUTED,
            anchor="w", justify="left", wraplength=280,
        )
        self.status_lbl.pack(fill="x", side="bottom")

    # ----------------------------------------------------------- actions
    def on_predict(self):
        try:
            readings = main.parse_readings_text(
                self.readings_text.get("1.0", "end-1c")
            )
        except main.EnergyPredictorError as exc:
            self._reset_outputs()
            self._set_status(str(exc))
            return

        result = main.predict(
            readings,
            self.future_var.get().strip(),
            time_unit=self.time_unit.get(),
            energy_unit=self.energy.get(),
        )
        if not result["success"]:
            self._reset_outputs()
            self._set_status(result["error"])
            return

        self._show_result(result)

    def _prefill(self):
        self.readings_text.delete("1.0", "end")
        self.readings_text.insert("1.0", self.SAMPLE)
        self.future_var.set("6")
        self._reset_outputs()
        self._set_status("")

    def clear(self):
        self.readings_text.delete("1.0", "end")
        self.future_var.set("")
        self._reset_outputs()
        self._set_status("")
        self.readings_text.focus_set()

    def _on_unit_change(self, _event=None):
        self._reset_outputs()
        self._set_status("")

    # ---------------------------------------------------------- display
    def _show_result(self, r):
        self.value_lbl.config(text=f"{r['predicted']:,.2f}")
        self.unit_lbl.config(text=r["energy_unit"])
        self.distance_out.config(text=r["formatted_distance"])
        self._set_status("")

    def _reset_outputs(self):
        self.value_lbl.config(text="—")
        self.unit_lbl.config(text=self.energy.get())
        self.distance_out.config(text="—")

    def _set_status(self, message):
        self.status_lbl.config(text=message, fg=ERR if message else MUTED)


def main_gui():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    root.title("Neighborhood Energy Demand Predictor")
    root.geometry("860x600")
    root.minsize(820, 560)
    root.configure(bg=BG)
    EnergyPredictorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main_gui()
