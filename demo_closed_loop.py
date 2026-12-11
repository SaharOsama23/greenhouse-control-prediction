"""Run Member 4 control against Member 3 engine (put greenhouse_simulation.py here)."""
from greenhouse_simulation import step
from greenhouse_control import decide
from greenhouse_prediction import predict

state = {"temperature": 34.0, "humidity": 80.0, "light_intensity": 30.0, "soil_moisture": 28.0}
devices, history, forecasts, count = {}, [], {}, 0
for tick in range(1, 1801):  # 1 hour, 2 s per tick
    state = step(state, devices, 2)
    history.append(dict(state))
    for c in decide(state, {}, devices)["commands"]:
        devices[c["device"]] = {"state": c["state"], "value": c["value"]}
        count += 1
        print(f"{tick*2/60:5.1f} min  {c['device']:10} {c['state']:3} {c['value']}")
    if tick in (150, 600, 1200):
        forecasts[tick + 300] = predict(history)["predicted_temperature"]
    if tick in forecasts:
        print(f"{tick*2/60:5.1f} min  predicted {forecasts[tick]}  actual {state['temperature']}")
print("commands:", count)
print("final:", state)
