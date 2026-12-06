# Neighborhood Energy Demand Predictor

A program that forecasts neighborhood electricity demand from time-stamped
readings using linear extrapolation. CpE 3108 Numerical Methods, Project 2.

## Run

```text
python interface.py
```

Python 3.10 or newer. Standard library only: Tkinter is used for the window and
the extrapolation chart, so there is nothing to `pip install`. The window opens
maximized; un-maximize it to resize.

## Input

The app starts empty, and the readings box shows a grey hint until you type.
Enter one reading per line as `time, value` (a space also works):

```text
1, 250
2, 262
3, 280
4, 301
```

Choose the energy and time units, enter the future time, then select
**Predict demand**. The result shows the predicted demand and how far the
future time is from the latest reading.

Linear extrapolation is computed from the two most recent readings:

```text
y = y2 + ((y2 - y1) / (t2 - t1)) * (t_future - t2)
```

Validation, parsing, and forecasting live in `main.py`; the interface and chart
live in `interface.py` and `plot.py`.

## Keyboard

| Key | Action |
| --- | --- |
| `Tab` / `Shift+Tab` | Move focus |
| `Enter` | Predict while in the Future time field |
| `Alt+P` | Predict |
| `Alt+C` | Clear |
| `Ctrl++` / `Ctrl+-` | Enlarge / shrink all text (100%–200%) |
| `Ctrl+0` | Reset text size |

## Accessibility

The interface follows WCAG 2.2 A/AA as applied to non-web software by
[WCAG2ICT](https://www.w3.org/TR/wcag2ict/) where the Tk platform permits it:

- **Contrast:** body text is 16.9:1, muted text 7.6:1, input borders 4.8:1,
  accent text and buttons 5.5:1, and error text 6.5:1.
- **Not colour alone:** the chart separates observations, observed trend, and
  extrapolation by shape and line style; errors start with `Error:`.
- **Resize text:** `Ctrl++` scales every font to 200%, and the window grows when
  needed. The chart redraws with fewer ticks so labels do not collide.
- **Focus visible:** 2 px accent focus indicators on the readings box, fields,
  dropdowns, and buttons.
- **Labels:** the readings box keeps its visible `RECENT READINGS` heading; the
  grey hint inside it is secondary and is never treated as input.
- **Text alternative:** a caption under the chart states the readings range,
  the two anchor readings, the future time, and the predicted value.
- **Keyboard and errors:** full tab order, Enter/Alt shortcuts, and invalid
  input moves focus to the field that needs attention.

**Known limitation:** Tkinter on Windows does not expose its widget tree through
UI Automation or MSAA, so WCAG 4.1.2 (Name, Role, Value) and 4.1.3 (Status
Messages) cannot be fully met with the standard library. Every control has a
visible label and the result is also presented as text, but a screen reader
will not receive the same programmatic structure as a native WinUI/Qt/wx
application. Closing that gap requires an accessibility bridge or a different
GUI toolkit.
