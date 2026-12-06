# Neighborhood Energy Demand Predictor (CPE 3108 Task)
# ====================================
# main.py - handles all the core logic and operations
# interface.py - handles the user interface
# ====================================
# Members:
# 1. Arcilla, Reuel Matthew
# 2. Cortes, Brylle Gilbert
# 3. Monte Siat, Aaron James
#
# HOW THE UI SHOULD USE THIS FILE
# -------------------------------
#   import main
#   result = main.predict(readings, future_time)
#   if result["success"]:
#       result["predicted"], result["distance"], result["warnings"] ...
#   else:
#       result["error"]
#
# Readings are a list of (time, value) pairs, e.g. [(1, 250.0), (2, 262.5)]
# where time is a number in the chosen time unit (hour/day/month) and
# value is the demand (kWh or MW). Nothing in here prints or asks for input,
# so the UI can be CLI, Tkinter, web, etc.
#
# Method: LINEAR EXTRAPOLATION (line through the two latest readings)

import math

TIME_UNITS = ("hour", "day", "month")
ENERGY_UNITS = ("kWh", "MW")


class EnergyPredictorError(Exception):
    """Raised for any invalid input; the message is safe to show the user."""


# ------------------------------------------------------------------
# Input handling / validation
# ------------------------------------------------------------------
def parse_readings_text(text):
    """
    Turn raw text into a list of (time, value) pairs.
    One reading per line, separated by a comma, space or tab:
        1, 250
        2, 262.5
    Raises EnergyPredictorError on a bad line.
    """
    readings = []
    for line_no, line in enumerate(str(text).splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        parts = line.replace(",", " ").replace("\t", " ").split()
        if len(parts) != 2:
            raise EnergyPredictorError(
                f"Line {line_no}: expected 'time, value' but got '{line}'.")
        try:
            readings.append((float(parts[0]), float(parts[1])))
        except ValueError:
            raise EnergyPredictorError(
                f"Line {line_no}: '{line}' contains a non-numeric entry.")
    return readings


def clean_readings(readings):
    """
    Validate and return readings as a list of (float, float) sorted by time.
    Checks: numeric, finite, no duplicate timestamps, non-negative energy.
    """
    if readings is None or len(readings) == 0:
        raise EnergyPredictorError("No readings were provided.")

    cleaned = []
    for item in readings:
        try:
            t, v = item
            t, v = float(t), float(v)
        except (TypeError, ValueError):
            raise EnergyPredictorError(
                f"Invalid reading {item!r}; each must be a (time, value) number pair.")
        if not (math.isfinite(t) and math.isfinite(v)):
            raise EnergyPredictorError(f"Reading {item!r} is not a finite number.")
        if v < 0:
            raise EnergyPredictorError(
                f"Reading {item!r} has negative energy demand.")
        cleaned.append((t, v))

    cleaned.sort(key=lambda r: r[0])

    for i in range(1, len(cleaned)):
        if cleaned[i][0] == cleaned[i - 1][0]:
            raise EnergyPredictorError(
                f"Duplicate timestamp {cleaned[i][0]:g}; each time needs one reading.")
    return cleaned


# ------------------------------------------------------------------
# Linear extrapolation (implemented from scratch)
# ------------------------------------------------------------------
def linear_extrapolate(readings, t_future):
    """
    Linear extrapolation using the two most recent readings:
        slope = (y2 - y1) / (t2 - t1)
        y     = y2 + slope * (t - t2)
    Returns (predicted, details_dict). `readings` must be cleaned/sorted.
    """
    if len(readings) < 2:
        raise EnergyPredictorError("Linear extrapolation needs at least 2 readings.")

    (t1, y1), (t2, y2) = readings[-2], readings[-1]
    slope = (y2 - y1) / (t2 - t1)
    predicted = y2 + slope * (t_future - t2)
    details = {
        "points_used": [(t1, y1), (t2, y2)],
        "slope": slope,
        "intercept": y2 - slope * t2,
        "equation": f"y = {y2:g} + ({slope:g})(t - {t2:g})",
    }
    return predicted, details


# ------------------------------------------------------------------
# Main entry point for the UI
# ------------------------------------------------------------------
def predict(readings, future_time, time_unit="hour", energy_unit="kWh"):
    """
    Predict demand at `future_time` using linear extrapolation.

    Parameters
        readings    : list of (time, value) pairs, any order
        future_time : number, same time unit as the readings
        time_unit   : label only ("hour", "day", "month")
        energy_unit : label only ("kWh", "MW")

    Returns a dict (never raises):
      success   : bool
      error     : str (only when success is False)
      predicted : predicted demand at future_time
      distance  : future_time - latest reading time (same time unit)
      latest    : (time, value) of the latest reading
      details   : slope, intercept, equation, points_used
      warnings  : list of str
      future_time, time_unit, energy_unit
    """
    try:
        try:
            future_time = float(future_time)
        except (TypeError, ValueError):
            raise EnergyPredictorError("Future time must be a number.")
        if not math.isfinite(future_time):
            raise EnergyPredictorError("Future time must be a finite number.")

        data = clean_readings(readings)
        latest_t, latest_v = data[-1]
        distance = future_time - latest_t

        if distance <= 0:
            raise EnergyPredictorError(
                f"Future time ({future_time:g}) must be later than the latest "
                f"reading time ({latest_t:g}); otherwise it is not extrapolation.")

        predicted, details = linear_extrapolate(data, future_time)

        # Reliability warnings
        warnings = []
        span = details["points_used"][1][0] - details["points_used"][0][0]
        if distance > span:
            warnings.append(
                f"The prediction is {distance:g} {time_unit}(s) ahead, farther than "
                f"the {span:g} {time_unit}(s) between the two readings used; "
                f"accuracy drops.")
        if len(data) > 2:
            warnings.append(
                f"Only the latest 2 of {len(data)} readings were used.")
        if details["slope"] == 0:
            warnings.append("Demand was flat between the last two readings, "
                            "so the prediction equals the latest reading.")
        if predicted < 0:
            warnings.append(
                "The raw prediction is negative, which is not physically possible "
                "for energy demand.")

        return {
            "success": True,
            "predicted": predicted,
            "distance": distance,
            "latest": (latest_t, latest_v),
            "future_time": future_time,
            "details": details,
            "warnings": warnings,
            "time_unit": time_unit,
            "energy_unit": energy_unit,
        }

    except EnergyPredictorError as e:
        return {"success": False, "error": str(e)}


def format_result(result):
    """Convenience: turn a predict() result into display-ready text lines."""
    if not result["success"]:
        return f"Error: {result['error']}"
    u, e = result["time_unit"], result["energy_unit"]
    lines = [
        "Method: Linear extrapolation",
        f"Predicted demand at {result['future_time']:g}: {result['predicted']:.2f} {e}",
        f"Distance from latest reading (t={result['latest'][0]:g}, "
        f"{result['latest'][1]:g} {e}): {result['distance']:g} {u}(s)",
    ]
    lines += [f"Warning: {w}" for w in result["warnings"]]
    return "\n".join(lines)


# ------------------------------------------------------------------
# Quick self-test (runs only when executing main.py directly)
# ------------------------------------------------------------------
if __name__ == "__main__":
    sample = [(1, 250), (2, 262), (3, 280), (4, 301)]
    print(format_result(predict(sample, 6)))
    print()
    print(format_result(predict(sample, 3)))        # special case: not in the future
    print(format_result(predict([(1, 250)], 5)))    # special case: too few readings
    print(format_result(predict([(1, 250), (1, 260)], 5)))  # duplicate timestamp