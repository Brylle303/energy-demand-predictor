# plot.py — extrapolation chart widget for the Neighborhood Energy Demand
# Predictor. Standard library only (tk.Canvas), no external plotting package.
#
#   plot = ExtrapolationPlot(parent, body_font=..., axis_font=...)
#   plot.show(readings, result)     # readings: [(time, value), ...]
#   plot.clear()                    # back to the empty state
#
# The chart shows every reading, the observed segment through the two anchor
# readings, the dashed extrapolation to the future time, and the prediction.

import math
import tkinter as tk

# Shared visual tokens (kept local so this module has no circular import).
BG = "#ffffff"
TEXT = "#111827"
MUTED = "#4b5563"
ACCENT = "#0f766e"
MARK = "#b45309"
GRID = "#e5e7eb"
AXIS = "#6b7280"


def nice_ticks(lo, hi, count=5):
    """Return human-friendly tick values covering [lo, hi]."""
    if not (math.isfinite(lo) and math.isfinite(hi)):
        return []
    if hi <= lo:
        hi = lo + 1.0
    span = hi - lo
    raw = span / max(1, count)
    exponent = math.floor(math.log10(raw))
    base = 10.0 ** exponent
    step = base
    for mult in (1.0, 2.0, 2.5, 5.0, 10.0):
        step = mult * base
        if step >= raw:
            break
    start = math.ceil(lo / step) * step
    ticks = []
    value = start
    guard = 0
    while value <= hi + step * 1e-9 and guard < 1000:
        ticks.append(round(value, 12))
        value += step
        guard += 1
    return ticks


class ExtrapolationPlot(tk.Canvas):
    def __init__(self, master, body_font, axis_font, **kwargs):
        kwargs.setdefault("bg", BG)
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(master, **kwargs)
        self.body_font = body_font
        self.axis_font = axis_font
        self._readings = []
        self._result = None
        self._empty = "Add readings on the left, then select Predict demand."
        self._job = None
        self._last_size = (0, 0)
        self.bind("<Configure>", self._on_configure)

    # ------------------------------------------------------------ public
    def set_fonts(self, body_font, axis_font):
        self.body_font = body_font
        self.axis_font = axis_font
        self._draw()

    def show(self, readings, result):
        self._readings = sorted(readings, key=lambda pair: pair[0])
        self._result = result
        self._draw()

    def clear(self, message=None):
        self._readings = []
        self._result = None
        if message:
            self._empty = message
        self._draw()

    # ------------------------------------------------------------- state
    def _on_configure(self, event):
        size = (event.width, event.height)
        if size == self._last_size:
            return
        self._last_size = size
        if self._job is not None:
            self.after_cancel(self._job)
        self._job = self.after(50, self._draw)

    def _draw(self):
        self._job = None
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if width < 40 or height < 40:
            return
        if not self._result or not self._readings:
            self.create_text(
                width / 2, height / 2, text=self._empty, fill=MUTED,
                font=self.body_font, width=max(120, width - 40),
                justify="center",
            )
            return
        self._draw_chart(width, height)

    # ------------------------------------------------------------ chart
    def _draw_chart(self, width, height):
        result = self._result
        readings = self._readings
        line = self.axis_font.metrics("linespace")
        future = float(result["future_time"])
        predicted = float(result["predicted"])
        (t1, y1), (t2, y2) = result["details"]["points_used"]

        # ---- data bounds
        xs = [t for t, _ in readings] + [future]
        ys = [v for _, v in readings] + [predicted]
        x_lo, x_hi = min(xs), max(xs)
        y_lo, y_hi = min(ys), max(ys)
        if x_hi <= x_lo:
            x_hi = x_lo + 1.0
        x_pad = (x_hi - x_lo) * 0.06
        x_lo -= x_pad
        x_hi += x_pad
        if y_hi <= y_lo:
            y_pad = max(1.0, abs(y_lo) * 0.10)
        else:
            y_pad = (y_hi - y_lo) * 0.12
        y_lo -= y_pad
        y_hi += y_pad

        # ---- margins and tick density
        bottom = line * 2 + 18
        right = max(20, self.axis_font.measure(self._fmt(x_hi)) // 2 + 6)

        legend = (
            ("dot", "Readings"),
            ("solid", "Observed"),
            ("dash", "Extrapolated"),
            ("diamond", "Prediction"),
        )
        sample = 20
        gap = 10
        widths = [sample + 6 + self.axis_font.measure(text) for _, text in legend]

        # Pick the number of y ticks that actually fits the space left after
        # the legend.  At 200% text the chart is short, so five ticks would
        # collide with the axis title and each other.
        y_count = 5
        y_ticks, y_labels = [], []
        left, top, rows = 0, 0, 1
        for _ in range(3):
            y_ticks = nice_ticks(y_lo, y_hi, y_count)
            if not y_ticks:
                return
            y_labels = [self._fmt(value) for value in y_ticks]
            left = (
                max(self.axis_font.measure(label) for label in y_labels)
                + line + 14
            )
            available = max(80, width - left - right)
            rows = 1
            used = 0
            for item_width in widths:
                if used and used + gap + item_width > available:
                    rows += 1
                    used = item_width
                else:
                    used += (gap if used else 0) + item_width
            top = rows * (line + 4) + 6
            plot_height = height - bottom - top
            if plot_height < 50:
                break
            fit = max(3, min(5, int(plot_height / (line * 2.0))))
            if fit == y_count:
                break
            y_count = fit

        px0, px1 = left, width - right
        py0, py1 = top, height - bottom
        if px1 - px0 < 60 or py1 - py0 < 50:
            self.create_text(
                width / 2, height / 2,
                text="Window too small to draw the chart.",
                fill=MUTED, font=self.body_font, width=max(120, width - 40),
                justify="center",
            )
            return

        # Keep x tick labels from running together on narrow charts.
        label_width = self.axis_font.measure(self._fmt(x_hi)) + 28
        x_count = max(2, min(6, int((px1 - px0) / label_width)))
        x_ticks = nice_ticks(x_lo, x_hi, x_count)
        if not x_ticks:
            return

        def sx(value):
            return px0 + (value - x_lo) / (x_hi - x_lo) * (px1 - px0)

        def sy(value):
            return py1 - (value - y_lo) / (y_hi - y_lo) * (py1 - py0)

        # ---- grid and tick labels
        for value, label in zip(y_ticks, y_labels):
            y = sy(value)
            self.create_line(px0, y, px1, y, fill=GRID, width=1)
            self.create_text(
                px0 - 8, y, text=label, anchor="e",
                fill=MUTED, font=self.axis_font,
            )
        for value in x_ticks:
            x = sx(value)
            self.create_line(x, py0, x, py1, fill=GRID, width=1)
            self.create_text(
                x, py1 + 5, text=self._fmt(value), anchor="n",
                fill=MUTED, font=self.axis_font,
            )

        # ---- axes and zero line
        self.create_line(px0, py0, px0, py1, fill=AXIS, width=1)
        self.create_line(px0, py1, px1, py1, fill=AXIS, width=1)
        if y_lo < 0 < y_hi:
            zero = sy(0)
            self.create_line(px0, zero, px1, zero, fill=AXIS, width=1, dash=(2, 3))

        # ---- axis titles
        self.create_text(
            (px0 + px1) / 2, height - 5,
            text=f"Time ({result['time_unit']})",
            anchor="s", fill=MUTED, font=self.axis_font,
        )
        self.create_text(
            line / 2 + 2, (py0 + py1) / 2,
            text=f"Demand ({result['energy_unit']})",
            anchor="center", angle=90, fill=MUTED, font=self.axis_font,
        )

        # ---- observed trend (solid) and extrapolation (dashed)
        self.create_line(
            sx(t1), sy(y1), sx(t2), sy(y2),
            fill=ACCENT, width=2,
        )
        self.create_line(
            sx(t2), sy(y2), sx(future), sy(predicted),
            fill=ACCENT, width=2, dash=(6, 4),
        )

        # ---- readings (anchors emphasised with a ring)
        for time, value in readings:
            x, y = sx(time), sy(value)
            is_anchor = (
                abs(time - t1) < 1e-9 or abs(time - t2) < 1e-9
            )
            if is_anchor:
                self.create_oval(
                    x - 7, y - 7, x + 7, y + 7,
                    outline=ACCENT, width=2,
                )
            radius = 5 if is_anchor else 3
            self.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                fill=TEXT, outline=BG, width=1,
            )

        # ---- prediction marker + annotation
        px, py = sx(future), sy(predicted)
        size = 7
        self.create_polygon(
            px, py - size, px + size, py, px, py + size, px - size, py,
            fill=MARK, outline=TEXT, width=1,
        )
        label = f"{predicted:,.2f} {result['energy_unit']}"
        label_width = self.body_font.measure(label)
        half = label_width / 2 + 4
        if px1 - px0 > label_width + 8:
            label_x = min(max(px, px0 + half), px1 - half)
        else:
            label_x = (px0 + px1) / 2

        need = line + 16
        space_above = py - py0
        space_below = py1 - py
        if space_above >= need or space_below < need:
            label_y = max(py - 14, py0 + line + 2)
            anchor = "s"
        else:
            label_y = min(py + 14, py1 - line - 2)
            anchor = "n"
        self.create_text(
            label_x, label_y, text=label, anchor=anchor,
            fill=TEXT, font=self.body_font,
        )

        # ---- legend
        cursor_x, cursor_y = left, 6
        for (kind, text), item_width in zip(legend, widths):
            if cursor_x > left and cursor_x + item_width > width - right:
                cursor_x = left
                cursor_y += line + 6
            mid_y = cursor_y + line / 2
            if kind == "dot":
                self.create_oval(
                    cursor_x + 8, mid_y - 4, cursor_x + 16, mid_y + 4,
                    fill=TEXT, outline=BG, width=1,
                )
            elif kind == "solid":
                self.create_line(
                    cursor_x + 2, mid_y, cursor_x + 22, mid_y,
                    fill=ACCENT, width=2,
                )
            elif kind == "dash":
                self.create_line(
                    cursor_x + 2, mid_y, cursor_x + 22, mid_y,
                    fill=ACCENT, width=2, dash=(5, 3),
                )
            else:
                self.create_polygon(
                    cursor_x + 12, mid_y - 5,
                    cursor_x + 17, mid_y,
                    cursor_x + 12, mid_y + 5,
                    cursor_x + 7, mid_y,
                    fill=MARK, outline=TEXT, width=1,
                )
            self.create_text(
                cursor_x + sample + 6, mid_y, text=text, anchor="w",
                fill=MUTED, font=self.axis_font,
            )
            cursor_x += item_width + gap

    # ------------------------------------------------------------ format
    @staticmethod
    def _fmt(value):
        if abs(value) < 1e-12:
            return "0"
        return f"{value:,.10g}"
