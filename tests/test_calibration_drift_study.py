"""Deterministic tests for the offline calibration comparison."""

import unittest
from dataclasses import replace

from tools.calibration_drift_study import bracketed_slope, synthetic_windows


class CalibrationDriftStudyTest(unittest.TestCase):
    def test_recovers_slope_on_either_side_with_unequal_window_times(self):
        for step, biased in ((0.05, 390), (-0.05, 210)):
            with self.subTest(step=step):
                a, b, returned = synthetic_windows(step, 2)
                self.assertAlmostEqual((b.means()[1] - a.means()[1]) / step, biased)
                self.assertAlmostEqual(bracketed_slope(a, b, returned), 300)

    def test_no_drift_and_dropped_readings(self):
        for drift in (0, -3):
            a, b, returned = synthetic_windows(0.05, drift)
            b = replace(b, samples=((3.0, 15 + 3.0 * drift), *b.samples[1:]))
            self.assertAlmostEqual(bracketed_slope(a, b, returned), 300)

    def test_rejects_missing_return_or_wrong_voltage(self):
        a, b, returned = synthetic_windows(0.05, 2)
        for bad in (replace(returned, samples=()), replace(returned, volts=0.01)):
            with self.assertRaises(ValueError):
                bracketed_slope(a, b, bad)

    def test_rejects_overlapping_windows_tiny_steps_and_nan(self):
        a, b, returned = synthetic_windows(0.05, 2)
        for bad in (replace(b, samples=a.samples), replace(b, volts=0.0001),
                    replace(b, samples=((3.45, float("nan")), *b.samples[1:]))):
            with self.assertRaises(ValueError):
                bracketed_slope(a, bad, returned)

    def test_linear_correction_does_not_handle_jumps(self):
        slope = bracketed_slope(*synthetic_windows(0.05, 2, jump=6))
        self.assertGreater(abs(slope - 300), 10)
