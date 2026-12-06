# Neighborhood Energy Demand Predictor (CPE 3108 Task)
# ====================================
# main.py - handles all the core logic and operations
# interface.py - handles the user interface
# ====================================
# Members:
# 1. Arcilla, Reuel Matthew
# 2. Cortes, Brylle Gilbert
# 3. Monte Siat, Aaron James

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
