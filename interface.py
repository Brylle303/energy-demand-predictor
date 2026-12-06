# interface.py — UI layer for the Neighborhood Energy Demand Predictor.
# CpE 3108 Project 2 · Linear extrapolation
#
# Run:  python interface.py
#
# All validation and forecasting live in main.py; this file only collects
# input, calls main.predict(), and displays the result dictionary.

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
WARN     = "#b45309"
OK       = "#047857"


class EnergyPredictorApp:
    SAMPLE = "1, 250\n2, 262\n3, 280\n4, 301"

    def __init__(self, root):
        self.root = root
        self.energy = tk.StringVar(value=main.ENERGY_UNITS[0])
        self.time_unit = tk.StringVar(value=main.TIME_UNITS[0])
        self.future_var = tk.StringVar(value="6")
        self._style()
        self._build()
        self.load_example()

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

        head = tk.Frame(outer, bg=BG)
        head.pack(fill="x", pady=(0, 14))
        tk.Label(
            head, text="Neighborhood Energy Demand Predictor",
            font=("Segoe UI Semibold", 17), bg=BG, fg=TEXT, anchor="w",
        ).pack(fill="x")
        tk.Label(
            head, text="Linear extrapolation  ·  CpE 3108 Numerical Methods",
            font=("Segoe UI", 9), bg=BG, fg=MUTED, anchor="w",
        ).pack(fill="x", pady=(2, 0))

        body = tk.Frame(outer, bg=BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3, minsize=440)
        body.columnconfigure(1, weight=2, minsize=380)
        body.rowconfigure(0, weight=1)

        left = self._card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        right = self._card(body)
        right.grid(row=0, column=1, sticky="nsew")

        self._build_left(left)
        self._build_right(right)

        tk.Label(
            outer,
            text="Interface layer — validation and forecasting are handled by main.predict().",
            font=("Segoe UI", 8), bg=BG, fg=MUTED, anchor="w",
        ).pack(fill="x", pady=(10, 0))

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

        tk.Label(
            card,
            text="One per line — time, demand. Times are numbers in the selected time unit.",
            font=("Segoe UI", 8), bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x", pady=(6, 6))

        self.readings_text = tk.Text(
            card, height=9, font=("Consolas", 10), bg="#fbfcfe", fg=TEXT,
            relief="flat", highlightthickness=1,
            highlightbackground=LINE, highlightcolor=ACCENT,
            insertbackground=TEXT, padx=10, pady=8, undo=True,
        )
        self.readings_text.pack(fill="both", expand=True)

        frow = tk.Frame(card, bg=CARD)
        frow.pack(fill="x", pady=(12, 0))
        tk.Label(
            frow, text="Future time", font=("Segoe UI", 9),
            bg=CARD, fg=TEXT,
        ).pack(side="left")
        self.future_entry = ttk.Entry(
            frow, textvariable=self.future_var, width=22,
        )
        self.future_entry.pack(side="left", padx=(8, 0))
        self.future_entry.bind("<Return>", lambda _e: self.on_predict())
        tk.Label(
            frow, text="(must be after the latest reading)",
            font=("Segoe UI", 8), bg=CARD, fg=MUTED,
        ).pack(side="left", padx=(8, 0))

        brow = tk.Frame(card, bg=CARD)
        brow.pack(fill="x", pady=(12, 0))
        ttk.Button(
            brow, text="Predict demand",
            style="Accent.TButton", command=self.on_predict,
        ).pack(side="left")
        ttk.Button(
            brow, text="Load example", command=self.load_example,
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            brow, text="Clear", command=self.clear,
        ).pack(side="left", padx=(8, 0))

    def _build_right(self, card):
        tk.Label(
            card, text="PREDICTION",
            font=("Segoe UI Semibold", 9), bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x")

        num = tk.Frame(card, bg=CARD)
        num.pack(fill="x", pady=(4, 2))
        self.value_lbl = tk.Label(
            num, text="—", font=("Segoe UI Semibold", 30),
            bg=CARD, fg=ACCENT,
        )
        self.value_lbl.pack(side="left")
        self.unit_lbl = tk.Label(
            num, text="kWh", font=("Segoe UI", 11), bg=CARD, fg=MUTED,
        )
        self.unit_lbl.pack(side="left", anchor="s", padx=(6, 0), pady=(0, 8))

        tk.Label(
            card, text="Linear extrapolation · latest two readings",
            font=("Segoe UI", 8), bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x")

        ttk.Separator(card, orient="horizontal").pack(fill="x", pady=10)

        tk.Label(
            card, text="DISTANCE FROM THE LATEST READING",
            font=("Segoe UI Semibold", 8), bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x")
        self.distance_out = tk.Label(
            card, text="—", font=("Segoe UI", 10), bg=CARD, fg=TEXT,
            anchor="w", justify="left", wraplength=330,
        )
        self.distance_out.pack(fill="x", pady=(2, 12))

        ttk.Separator(card, orient="horizontal").pack(fill="x", pady=(0, 10))

        details = tk.Frame(card, bg=CARD)
        details.pack(fill="x")
        details.columnconfigure(1, weight=1)

        rows = (
            ("Latest reading", "latest_out"),
            ("Based on", "anchor_out"),
            ("Rate of change", "rate_out"),
            ("Equation", "eq_out"),
        )
        for i, (caption, attr) in enumerate(rows):
            tk.Label(
                details, text=caption, font=("Segoe UI", 9),
                bg=CARD, fg=MUTED, anchor="w",
            ).grid(row=i, column=0, sticky="w", pady=(0, 6))
            value = tk.Label(
                details, text="—", font=("Segoe UI", 9),
                bg=CARD, fg=TEXT, anchor="w", justify="left", wraplength=230,
            )
            value.grid(row=i, column=1, sticky="w", padx=(10, 0), pady=(0, 6))
            setattr(self, attr, value)

        tk.Label(
            card, text="NOTICES",
            font=("Segoe UI Semibold", 8), bg=CARD, fg=MUTED, anchor="w",
        ).pack(fill="x", pady=(6, 0))
        self.warn_lbl = tk.Label(
            card, text="None", font=("Segoe UI", 9), bg=CARD, fg=MUTED,
            anchor="w", justify="left", wraplength=330,
        )
        self.warn_lbl.pack(fill="x", pady=(2, 0))

        self.status_lbl = tk.Label(
            card, text="", font=("Segoe UI", 9), bg=CARD, fg=MUTED,
            anchor="w", justify="left", wraplength=330,
        )
        self.status_lbl.pack(fill="x", side="bottom", pady=(10, 0))

    # ----------------------------------------------------------- actions
    def on_predict(self):
        try:
            readings = main.parse_readings_text(
                self.readings_text.get("1.0", "end-1c")
            )
        except main.EnergyPredictorError as exc:
            self._reset_outputs()
            self._set_status(str(exc), "error")
            return

        result = main.predict(
            readings,
            self.future_var.get().strip(),
            time_unit=self.time_unit.get(),
            energy_unit=self.energy.get(),
        )
        if not result["success"]:
            self._reset_outputs()
            self._set_status(result["error"], "error")
            return

        self._show_result(result)

    def load_example(self):
        self.readings_text.delete("1.0", "end")
        self.readings_text.insert("1.0", self.SAMPLE)
        self.future_var.set("6")
        self._reset_outputs()
        self._set_status("Example loaded — press Predict demand.", "muted")

    def clear(self):
        self.readings_text.delete("1.0", "end")
        self.future_var.set("")
        self._reset_outputs()
        self._set_status("Cleared. Enter at least 2 readings.", "muted")
        self.readings_text.focus_set()

    def _on_unit_change(self, _event=None):
        self._reset_outputs()
        self._set_status("Units changed — press Predict demand to recompute.", "muted")

    # ---------------------------------------------------------- display
    def _show_result(self, r):
        e, u = r["energy_unit"], r["time_unit"]
        latest_t, latest_v = r["latest"]
        (t1, y1), (t2, y2) = r["details"]["points_used"]

        self.value_lbl.config(text=f"{r['predicted']:,.2f}")
        self.unit_lbl.config(text=e)
        self.distance_out.config(text=r["formatted_distance"])
        self.latest_out.config(text=f"{latest_v:.2f} {e} at t = {latest_t:g} {u}")
        self.anchor_out.config(text=f"t={t1:g} ({y1:g}) → t={t2:g} ({y2:g})")
        self.rate_out.config(text=f"{r['details']['slope']:+,.2f} {e}/{u}")
        self.eq_out.config(text=r["details"]["equation"])

        if r["warnings"]:
            self.warn_lbl.config(
                text="\n".join(f"• {w}" for w in r["warnings"]), fg=WARN
            )
            self._set_status("Prediction computed — see notices.", "muted")
        else:
            self.warn_lbl.config(text="None", fg=MUTED)
            self._set_status("Prediction computed.", "ok")

    def _reset_outputs(self):
        self.value_lbl.config(text="—")
        self.unit_lbl.config(text=self.energy.get())
        self.distance_out.config(text="—")
        self.latest_out.config(text="—")
        self.anchor_out.config(text="—")
        self.rate_out.config(text="—")
        self.eq_out.config(text="—")
        self.warn_lbl.config(text="None", fg=MUTED)

    def _set_status(self, message, kind="muted"):
        colors = {"muted": MUTED, "error": ERR, "warn": WARN, "ok": OK}
        self.status_lbl.config(text=message, fg=colors.get(kind, MUTED))


def main_gui():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    root.title("Neighborhood Energy Demand Predictor")
    root.geometry("980x700")
    root.minsize(920, 660)
    root.configure(bg=BG)
    EnergyPredictorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main_gui()
