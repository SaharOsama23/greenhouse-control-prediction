# Member 4 - Intelligent Control & Prediction

Python 3.9+, standard library only.

## Use (Member 5)
```python
from greenhouse_control import decide
from greenhouse_prediction import predict
result = decide(readings, settings, current_devices)
forecast = predict(history)
```
- `readings`: temperature, humidity, light_intensity, soil_moisture.
- `settings`: `{}` for defaults, or per parameter, e.g. `{"temperature": {"max_value": 30, "hysteresis": 1}}`.
- `current_devices`: `{"fan": {"state": "ON", "value": 80, "mode": "auto"}}`. **`mode` must be passed**, otherwise the device is treated as auto.
- `history`: list of readings with `temperature`, `humidity`, `timestamp` (ISO 8601 UTC). Without timestamps, 2 s spacing is assumed. Send at least the last 2 minutes.
- Update device states as soon as a command is created, so it is not generated again before the ack.

## Thresholds and hysteresis (project assumptions, not crop-specific)
| Reading | Turns ON | Turns OFF | Device |
|---|---|---|---|
| Temperature | > 28 C | <= 27 C | fan (50/75/100 %), window (90/180) |
| Humidity | > 70 % | <= 65 % | window |
| Soil moisture | < 35 % | >= 45 % | water_pump |
| Light | < 50 % | >= 75 % | grow_light at 30 % |

The window closes only when both temperature and humidity are below their OFF points. The gap between ON and OFF stops rapid switching. Lamp level 30 % gives about 64.5 % light in the simulation, which stays inside the band.

## Control flowchart
```mermaid
flowchart TD
  A[Readings + settings + devices] --> B{Valid readings?}
  B -- No --> E[Raise ValueError]
  B -- Yes --> C[Apply ON/OFF thresholds with hysteresis]
  C --> D{Device in manual?}
  D -- Yes --> S[Skip]
  D -- No --> F{Differs from current state?}
  F -- No --> S
  F -- Yes --> G[Add command and reason]
  S --> R[Return commands + reason]
  G --> R
```

## Prediction
Least-squares line over the last 2 minutes, extended 10 minutes with a fading slope (time constant 180 s), then limited to valid ranges. It assumes recent behavior continues; it does not know future device changes.

## Tests
`python -m unittest test_member4` (11 cases: missing device values, normal, hot, hysteresis, no repeats, manual, dry/dark/humid, custom settings, trend, single reading, empty history).
`python demo_closed_loop.py` runs one simulated hour; it needs Member 3's `greenhouse_simulation.py` in the same folder.
