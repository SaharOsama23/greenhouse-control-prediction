import unittest
from greenhouse_control import decide
from greenhouse_prediction import predict

OK = {"temperature": 26, "humidity": 60, "light_intensity": 60, "soil_moisture": 50}


def run(devices=None, **changes):
    out = decide({**OK, **changes}, {}, devices or {})
    return {c["device"]: c for c in out["commands"]}


class Control(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(run(), {})

    def test_hot(self):
        c = run(temperature=33)
        self.assertEqual((c["fan"]["value"], c["servo"]["value"]), (100, 180))

    def test_hysteresis(self):
        on = {"fan": {"state": "ON", "value": 50}}
        self.assertNotIn("fan", run(on, temperature=27.5))
        self.assertEqual(run(on, temperature=26.9)["fan"]["state"], "OFF")
        self.assertNotIn("fan", run(temperature=27.5))

    def test_no_repeat(self):
        self.assertNotIn("water_pump", run({"water_pump": {"state": "ON", "value": 100}},
                                           soil_moisture=30))

    def test_missing_values(self):
        run({"fan": {"state": "ON", "value": None},
             "servo": {"state": "ON", "value": None}}, temperature=30)
        self.assertNotIn("water_pump", run({"water_pump": {"state": "ON", "value": 0}},
                                           soil_moisture=30))

    def test_manual_untouched(self):
        self.assertNotIn("fan", run({"fan": {"state": "OFF", "mode": "manual"}}, temperature=35))

    def test_dry_dark_humid(self):
        c = run(soil_moisture=20, light_intensity=20, humidity=85)
        self.assertEqual(set(c), {"water_pump", "grow_light", "servo"})

    def test_custom_settings(self):
        out = decide(OK, {"temperature": {"max_value": 24}}, {})
        self.assertIn("fan", [c["device"] for c in out["commands"]])


class Prediction(unittest.TestCase):
    def test_rising_trend(self):
        history = [{"temperature": 25 + i * 0.01, "humidity": 60} for i in range(100)]
        p = predict(history)
        self.assertAlmostEqual(p["predicted_temperature"], 26.86, places=1)
        self.assertEqual(p["predicted_humidity"], 60)

    def test_single_reading(self):
        self.assertEqual(predict([OK])["predicted_temperature"], 26)

    def test_empty(self):
        with self.assertRaises(ValueError):
            predict([])


if __name__ == "__main__":
    unittest.main()
