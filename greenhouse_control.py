"""Member 4 - Intelligent Control with hysteresis. Standalone (no FastAPI/DB)."""
import math

# Same shape as the ControlSettings table (min_value / max_value / hysteresis).
DEFAULT_SETTINGS = {
    "temperature": {"max_value": 28.0, "hysteresis": 1.0},
    "humidity": {"max_value": 70.0, "hysteresis": 5.0},
    "soil_moisture": {"min_value": 35.0, "hysteresis": 10.0},
    "light_intensity": {"min_value": 50.0, "hysteresis": 25.0},
}
LAMP_LEVEL = 30  # % : lifts natural light without crossing the OFF threshold


def decide(readings: dict, settings: dict, current_devices: dict) -> dict:
    """Return only the commands that change a device, plus the reason."""
    for key in DEFAULT_SETTINGS:
        v = readings.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"Invalid or missing reading: {key}")
    cfg = {k: {**d, **(settings or {}).get(k, {})} for k, d in DEFAULT_SETTINGS.items()}

    def device(name):
        return (current_devices or {}).get(name, {})

    def is_on(name):
        return str(device(name).get("state", "OFF")).upper() == "ON"

    def too_high(key, active):
        c = cfg[key]
        limit = c["max_value"] - (c["hysteresis"] if active else 0)
        return readings[key] > limit

    def too_low(key, active):
        c = cfg[key]
        if active:
            return readings[key] < c["min_value"] + c["hysteresis"]
        return readings[key] < c["min_value"]

    commands, reasons = [], []

    def want(name, on, value, reason):
        if str(device(name).get("mode", "auto")).lower() == "manual":
            return
        value = value if on else 0
        if on == is_on(name) and (not on or name == "water_pump" or device(name).get("value") == value):
            return
        commands.append({"device": name, "state": "ON" if on else "OFF", "value": value})
        reasons.append(f"{name} {'ON' if on else 'OFF'}: {reason}")

    t, h = readings["temperature"], readings["humidity"]
    s, light = readings["soil_moisture"], readings["light_intensity"]

    # Fan: temperature only. Speed only steps up while running (no chattering).
    hot = too_high("temperature", is_on("fan"))
    excess = t - cfg["temperature"]["max_value"]
    speed = 100 if excess >= 4 else 75 if excess >= 2 else 50
    if is_on("fan"):
        speed = max(speed, device("fan").get("value") or 0)
    want("fan", hot, speed, f"temperature is {t:.1f} C")

    # Window: opens for high temperature OR high humidity.
    open_for_t = too_high("temperature", is_on("servo"))
    open_for_h = too_high("humidity", is_on("servo"))
    angle = 180 if excess >= 4 else 90
    if is_on("servo"):
        angle = max(angle, device("servo").get("value") or 0)
    want("servo", open_for_t or open_for_h, angle,
         f"temperature {t:.1f} C, humidity {h:.1f} %")

    want("water_pump", too_low("soil_moisture", is_on("water_pump")), 100,
         f"soil moisture is {s:.1f} %")
    want("grow_light", too_low("light_intensity", is_on("grow_light")), LAMP_LEVEL,
         f"light intensity is {light:.1f} %")

    return {"commands": commands,
            "reason": "; ".join(reasons) or "No change needed"}
