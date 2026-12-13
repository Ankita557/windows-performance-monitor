import unittest
import pandas as pd
from analyze import drain_rates

def log(percent, plugged):
    index = pd.date_range("2026-01-01", periods=len(percent), freq="1min")
    return pd.DataFrame({"battery_percent": percent, "plugged_in": plugged}, index=index)

class DrainRateTests(unittest.TestCase):
    gap = pd.Timedelta("3min")

    def test_steady_drain(self):
        df = log([100 - i * 0.5 for i in range(21)], [0] * 21)
        self.assertAlmostEqual(drain_rates(df, self.gap)[0][2], 30.0)

    def test_ignores_plugged_in(self):
        self.assertEqual(drain_rates(log([80] * 21, [1] * 21), self.gap), [])

    def test_ignores_short_stretch(self):
        self.assertEqual(drain_rates(log([80] * 5, [0] * 5), self.gap), [])

if __name__ == "__main__":
    unittest.main()
