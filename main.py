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
# HOW THE UI (interface.py) SHOULD USE THIS FILE
# ----------------------------------------------
#   import main
#   result = main.predict(readings, future_time, time_unit="hour", energy_unit="kWh")
#   if result["success"]:
#       result["predicted"]          # float: predicted demand
#       result["distance"]           # float: distance from latest reading
#       result["formatted_distance"] # str: readable breakdown (e.g., hours + days if unit is hour)
#       result["warnings"]           # list[str]: reliability or special-case notices
#   else:
#       result["error"]              # str: user-safe validation message
#
# Readings are a list of (time, value) pairs, e.g. [(1, 250.0), (2, 262.5)]
# where time is a numeric step in the chosen time unit (hour/day/month) and
# value is the energy demand (kWh or MW).
#
# Method: LINEAR EXTRAPOLATION (line through the two latest readings)

from datetime import datetime

TIME_FORMATS = ["%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"]
UNIT = "kWh"


def parse_time(text):
    text = text.strip()
    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    raise ValueError("Invalid time '%s'. Use YYYY-MM-DD HH:MM" % text)


def read_readings():
    print("Enter readings as: YYYY-MM-DD HH:MM, value")
    print("Press Enter on an empty line when done.")
    readings = {}
    while True:
        line = input("> ").strip()
        if line == "":
            break
        try:
            time_text, value_text = line.split(",")
            t = parse_time(time_text)
            v = float(value_text)
            if v < 0:
                print("  Rejected: demand cannot be negative.")
                continue
        except ValueError as e:
            print("  Rejected:", e if "Invalid time" in str(e) else "format must be 'time, value'")
            continue
        readings.setdefault(t, []).append(v)  # group duplicates

    # Duplicate timestamps are averaged into one reading
    merged = [(t, sum(vs) / len(vs)) for t, vs in readings.items()]
    merged.sort(key=lambda r: r[0])
    return merged


def linear_extrapolate(x, y, xq):
    # Line through the last two readings
    x1, x2 = x[-2], x[-1]
    y1, y2 = y[-2], y[-1]
    slope = (y2 - y1) / (x2 - x1)
    return y2 + slope * (xq - x2)


def format_distance(hours):
    days = hours / 24.0
    whole_days = int(hours // 24)
    rem_hours = hours - whole_days * 24
    return "%.2f hours (%.2f days, i.e. %d day(s) %.2f hour(s))" % (
        hours, days, whole_days, rem_hours)


def main():
    print("=== Neighborhood Energy Demand Predictor (Linear Extrapolation) ===")
    readings = read_readings()

    if len(readings) < 2:
        print("Error: need at least 2 distinct timestamped readings.")
        return

    times = [r[0] for r in readings]
    values = [r[1] for r in readings]
    latest_time, latest_value = times[-1], values[-1]

    # Future time to predict
    while True:
        try:
            target = parse_time(input("Future time to predict (YYYY-MM-DD HH:MM): "))
        except ValueError as e:
            print(" ", e)
            continue
        if target <= latest_time:
            print("  Must be later than the latest reading (%s)." % latest_time)
            continue
        break

    # Convert timestamps to hours since the first reading
    origin = times[0]
    x = [(t - origin).total_seconds() / 3600.0 for t in times]
    xq = (target - origin).total_seconds() / 3600.0

    predicted = linear_extrapolate(x, values, xq)

    notes = []
    if predicted < 0:
        notes.append("Raw result was negative (%.2f); clamped to 0." % predicted)
        predicted = 0.0

    distance_hours = (target - latest_time).total_seconds() / 3600.0
    if distance_hours > x[-1] - x[0]:
        notes.append("Prediction is farther ahead than the span of your data; "
                     "treat it as low-reliability.")

    print()
    print("Method              : Linear extrapolation")
    print("Latest reading      : %.2f %s at %s" % (latest_value, UNIT, latest_time))
    print("Predicted demand    : %.2f %s at %s" % (predicted, UNIT, target))
    print("Distance from latest:", format_distance(distance_hours))
    for n in notes:
        print("Note:", n)


if __name__ == "__main__":
    main()
import math

TIME_UNITS = ("hour", "day", "month")
ENERGY_UNITS = ("kWh", "MW")


class EnergyPredictorError(Exception):
    """Raised for any invalid input; the message is safe to show in interface.py."""


# ------------------------------------------------------------------
# Input handling & validation
# ------------------------------------------------------------------
def parse_readings_text(text):
    """
    Parse raw text (e.g., from a multi-line text box or pasted CLI lines)
    into a list of (time, value) float pairs.
    Accepted formats per line: 'time, value' or 'time value'
    Raises EnergyPredictorError on malformed lines.
    """
    readings = []
    for line_no, line in enumerate(str(text).splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        parts = line.replace(",", " ").replace("\t", " ").split()
        if len(parts) != 2:
            raise EnergyPredictorError(
                f"Line {line_no}: expected 'time, value' but got '{line}'."
            )
        try:
            readings.append((float(parts[0]), float(parts[1])))
        except ValueError:
            raise EnergyPredictorError(
                f"Line {line_no}: '{line}' contains a non-numeric entry."
            )
    return readings


def clean_readings(readings):
    """
    Validate and normalize readings into a chronologically sorted list of
    (float, float) pairs.
    - Rejects empty inputs, NaN/Inf, negative demand, and duplicate timestamps
      (since duplicate timestamps cause division by zero in linear extrapolation).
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
                f"Invalid reading {item!r}; each entry must be a (time, value) number pair."
            )

        if not (math.isfinite(t) and math.isfinite(v)):
            raise EnergyPredictorError(f"Reading {item!r} must contain finite numbers.")
        if v < 0:
            raise EnergyPredictorError(
                f"Reading {item!r} has negative energy demand ({v:g}), which is invalid."
            )

        cleaned.append((t, v))

    cleaned.sort(key=lambda r: r[0])

    for i in range(1, len(cleaned)):
        if cleaned[i][0] == cleaned[i - 1][0]:
            raise EnergyPredictorError(
                f"Duplicate timestamp {cleaned[i][0]:g} detected; "
                "each timestamp must be unique to avoid division by zero."
            )

    return cleaned


# ------------------------------------------------------------------
# Linear extrapolation (implemented from scratch)
# ------------------------------------------------------------------
def linear_extrapolate(readings, t_future):
    """
    Compute linear extrapolation using the two most recent readings:
        slope = (y2 - y1) / (t2 - t1)
        y     = y2 + slope * (t_future - t2)

    Returns (predicted_value, details_dict). `readings` must be cleaned/sorted.
    """
    if len(readings) < 2:
        raise EnergyPredictorError("Linear extrapolation requires at least 2 distinct readings.")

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
# Formatting helpers
# ------------------------------------------------------------------
def format_distance(distance, time_unit="hour"):
    """Format the prediction distance cleanly in the selected time unit."""
    if time_unit == "hour" and distance >= 24:
        days = distance / 24.0
        whole_days = int(distance // 24)
        rem_hours = distance - whole_days * 24
        return f"{distance:g} hour(s) ({days:.2f} days, i.e., {whole_days} day(s) {rem_hours:g} hour(s))"
    return f"{distance:g} {time_unit}(s)"


def format_result(result):
    """Convert a predict() result dictionary into display-ready text lines."""
    if not result["success"]:
        return f"Error: {result['error']}"

    u, e = result["time_unit"], result["energy_unit"]
    latest_t, latest_v = result["latest"]
    lines = [
        "Method              : Linear Extrapolation",
        f"Latest reading      : {latest_v:.2f} {e} at t = {latest_t:g} {u}(s)",
        f"Predicted demand    : {result['predicted']:.2f} {e} at t = {result['future_time']:g} {u}(s)",
        f"Distance from latest: {result['formatted_distance']}",
    ]
    lines += [f"Warning: {w}" for w in result["warnings"]]
    return "\n".join(lines)


# ------------------------------------------------------------------
# Main entry point for interface.py
# ------------------------------------------------------------------
def predict(readings, future_time, time_unit="hour", energy_unit="kWh"):
    """
    Forecast energy demand at `future_time` using linear extrapolation.

    Parameters
        readings    : list of (time, value) numeric pairs in any order
        future_time : numeric target time in the same unit as `readings`
        time_unit   : "hour", "day", or "month"
        energy_unit : "kWh" or "MW"

    Returns a dictionary (never raises uncaught exceptions to the UI):
        success            : bool
        error              : str (present when success is False)
        predicted          : float (raw linear extrapolation result)
        distance           : float (future_time - latest_t)
        formatted_distance : str
        latest             : (latest_t, latest_v)
        future_time        : float
        details            : dict (points_used, slope, intercept, equation)
        warnings           : list[str]
        time_unit          : str
        energy_unit        : str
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
                f"Future time ({future_time:g} {time_unit}) must be greater than the "
                f"latest reading time ({latest_t:g} {time_unit}) for forward extrapolation."
            )

        predicted, details = linear_extrapolate(data, future_time)

        # Reliability and edge-case warnings
        warnings = []
        total_span = data[-1][0] - data[0][0]
        last_step = details["points_used"][1][0] - details["points_used"][0][0]

        if distance > total_span:
            warnings.append(
                f"Prediction horizon ({distance:g} {time_unit}(s)) exceeds the total span "
                f"of recorded data ({total_span:g} {time_unit}(s)); treat as low-reliability."
            )
        elif distance > last_step:
            warnings.append(
                f"Prediction distance ({distance:g} {time_unit}(s)) is larger than the "
                f"interval between the last two readings ({last_step:g} {time_unit}(s)); accuracy may drop."
            )

        if len(data) > 2:
            warnings.append(
                f"Linear extrapolation uses only the 2 latest readings out of {len(data)} provided."
            )

        if details["slope"] == 0:
            warnings.append(
                "Demand was flat between the last two readings (slope = 0); "
                "predicted demand equals the latest reading."
            )

        if predicted < 0:
            warnings.append(
                f"Extrapolated demand is negative ({predicted:.2f} {energy_unit}) due to a steep "
                "downward trend, which is physically impossible in practice."
            )

        return {
            "success": True,
            "predicted": predicted,
            "distance": distance,
            "formatted_distance": format_distance(distance, time_unit),
            "latest": (latest_t, latest_v),
            "future_time": future_time,
            "details": details,
            "warnings": warnings,
            "time_unit": time_unit,
            "energy_unit": energy_unit,
        }

    except EnergyPredictorError as e:
        return {"success": False, "error": str(e)}


# ------------------------------------------------------------------
# Quick self-test (runs only when executing main.py directly)
# ------------------------------------------------------------------
if __name__ == "__main__":
    sample = [(1, 250), (2, 262), (3, 280), (4, 301)]
    print("--- Normal Case ---")
    print(format_result(predict(sample, 6, time_unit="hour", energy_unit="kWh")))
    print("\n--- Special Case 1: Target Time <= Latest Reading ---")
    print(format_result(predict(sample, 3)))
    print("\n--- Special Case 2: Fewer Than 2 Readings ---")
    print(format_result(predict([(1, 250)], 5)))
    print("\n--- Special Case 3: Duplicate Timestamp ---")
    print(format_result(predict([(1, 250), (1, 260)], 5)))
