"""Offline comparison only. This module does not import or control lab devices."""

import math
from dataclasses import dataclass
from statistics import fmean


@dataclass(frozen=True)
class Window:
    """Settled synthetic samples as (monotonic seconds, MHz), with applied volts."""

    volts: float
    samples: tuple[tuple[float, float], ...]

    def means(self) -> tuple[float, float]:
        if len(self.samples) < 3 or not all(
            math.isfinite(x) for pair in self.samples for x in pair
        ):
            raise ValueError("need at least three finite samples per window")
        if any(a[0] >= b[0] for a, b in zip(self.samples, self.samples[1:])):
            raise ValueError("sample times must increase")
        return fmean(x[0] for x in self.samples), fmean(x[1] for x in self.samples)


def bracketed_slope(a: Window, b: Window, returned: Window) -> float:
    """Remove additive linear drift; raise on a missing or invalid bracket."""
    if not all(math.isfinite(w.volts) for w in (a, b, returned)):
        raise ValueError("nonfinite voltage")
    if abs(returned.volts - a.volts) > 5e-5:
        raise ValueError("return voltage does not match baseline")
    step = b.volts - a.volts
    if abs(step) < 1e-3:
        raise ValueError("calibration step is too small")
    t_a, f_a = a.means()
    t_b, f_b = b.means()
    t_r, f_r = returned.means()
    if not (a.samples[-1][0] < b.samples[0][0] and b.samples[-1][0] < returned.samples[0][0]):
        raise ValueError("windows must not overlap and must be in A–B–A order")
    weight = (t_b - t_a) / (t_r - t_a)
    return ((f_b - f_a) - weight * (f_r - f_a)) / step


def synthetic_windows(step: float, drift: float, *, jump: float = 0.0) -> tuple[Window, ...]:
    """Irregular sampling, true slope 300 MHz/V; optional jump starts in B."""
    times = ((1.0, 1.4, 1.95), (3.45, 3.7, 3.95), (5.35, 5.95, 6.4))
    return tuple(
        Window(v, tuple((t, 300 * v + drift * t + (jump if t >= 3.7 else 0.0)) for t in group))
        for v, group in zip((0.0, step, 0.0), times)
    )


def main() -> None:
    for step in (0.05, -0.05):
        a, b, returned = synthetic_windows(step, 2.0)
        current = (b.means()[1] - a.means()[1]) / step
        print(f"{step:+.2f} V: two windows {current:.1f}, bracket {bracketed_slope(a, b, returned):.1f} MHz/V")


if __name__ == "__main__":
    main()
