# Offline calibration drift study

The app's current calibration compares two settled frequency averages. A drift in frequency during the voltage step can change the inferred tuning slope and suggested gains. The following standalone study does not import the app, connect devices, or change settings:

```sh
python tools/calibration_drift_study.py
python -m unittest discover -s tests -p 'test_calibration_drift_study.py'
```

With a synthetic 300 MHz/V slope and 2 MHz/s linear drift, +0.05 V gives 390 MHz/V and −0.05 V gives 210 MHz/V using two averages. Bracketing the trial window with two baseline windows recovers 300 MHz/V in both cases. The baseline is interpolated to the mean timestamp of the trial samples, so equally spaced samples are not required.

This is not an app change or hardware validation. The study rejects missing returns, bad sample order and invalid voltage steps; it cannot distinguish jumps, hysteresis, settling or curved drift from tuning. Before any instrument integration, test the existing abort and safe-return behavior with fakes, check the device-reported applied voltage, and repeat the bracket before using a slope to set gains. The app's timestamps are when samples were first seen, not independent instrument acquisition times.
