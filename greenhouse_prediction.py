"""Member 4 - Prediction using a damped linear trend (least squares). Standalone."""
import math
from datetime import datetime

HORIZON_MINUTES = 10
WINDOW_SECONDS = 120        # use the last 2 minutes only
DAMPING_SECONDS = 180       # the trend fades as conditions settle
SAMPLE_INTERVAL_SECONDS = 2  # used when timestamps are missing


def _seconds(history):
    if all("timestamp" in r for r in history):
        times = [datetime.fromisoformat(str(r["timestamp"]).replace("Z", "+00:00")).timestamp()
                 for r in history]
    else:
        times = [i * SAMPLE_INTERVAL_SECONDS for i in range(len(history))]
    return times


def _forecast(x, y):
    """Fit y = a*x + b where x=0 is now, then extend with a fading slope."""
    n = len(x)
    if n < 2:
        return y[-1]
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((v - mx) ** 2 for v in x)
    if sxx == 0:
        return y[-1]
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx
    ahead = DAMPING_SECONDS * (1 - math.exp(-HORIZON_MINUTES * 60 / DAMPING_SECONDS))
    return my + slope * (ahead - mx)


def predict(history: list) -> dict:
    if not history:
        raise ValueError("history must contain at least one reading")
    rows = sorted(zip(_seconds(history), history), key=lambda p: p[0])
    now = rows[-1][0]
    rows = [(t - now, r) for t, r in rows if now - t <= WINDOW_SECONDS]
    x = [t for t, _ in rows]
    temp = _forecast(x, [float(r["temperature"]) for _, r in rows])
    hum = _forecast(x, [float(r["humidity"]) for _, r in rows])
    return {
        "predicted_temperature": round(max(5.0, min(temp, 50.0)), 2),
        "predicted_humidity": round(max(0.0, min(hum, 100.0)), 2),
        "prediction_horizon_minutes": HORIZON_MINUTES,
    }
