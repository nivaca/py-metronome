"""El tempo: sus límites, su nombre italiano y el tempo marcado a golpes.

TapTempo viene de la cuenta previa de py-slowdown (countin.py), del mismo
autor: la mediana de los intervalos entre los últimos golpes, para que un
golpe desparejo no mueva el resultado.
"""

from __future__ import annotations

import time

MIN_BPM, MAX_BPM = 20, 300
DEFAULT_BPM = 120

# Each marking holds from its tempo up to the next one (the usual ranges, made to meet)
MARKINGS = (
    (20, "Grave"),
    (40, "Largo"),
    (60, "Larghetto"),
    (66, "Adagio"),
    (76, "Andante"),
    (108, "Moderato"),
    (120, "Allegro"),
    (156, "Vivace"),
    (176, "Presto"),
    (200, "Prestissimo"),
)


def clamp(bpm: float) -> int:
    """BPM rounded and kept between MIN_BPM and MAX_BPM."""
    return int(min(MAX_BPM, max(MIN_BPM, round(bpm))))


def marking(bpm: float) -> str:
    """The Italian marking of BPM (the same in every language)."""
    name = MARKINGS[0][1]
    for low, text in MARKINGS:
        if bpm >= low:
            name = text
    return name


class TapTempo:
    """The tempo of taps: the median of the intervals between the last taps; a pause of more than PAUSE seconds
    begins a new count."""

    PAUSE = 2.0
    KEEP = 8  # taps measured (seven intervals)

    def __init__(self) -> None:
        self.times: list[float] = []

    def tap(self, when: float | None = None) -> int | None:
        """A tap at WHEN (seconds; now if None): the tempo in BPM so far, or None after the first tap."""
        when = time.monotonic() if when is None else when
        # una pausa larga empieza a contar de nuevo
        if self.times and when - self.times[-1] > self.PAUSE:
            self.times = []
        self.times = (self.times + [when])[-self.KEEP:]
        if len(self.times) < 2:
            return None
        intervals = sorted(b - a for a, b in zip(self.times, self.times[1:]))
        middle = len(intervals) // 2
        median = intervals[middle] if len(intervals) % 2 else (intervals[middle - 1] + intervals[middle]) / 2
        # (dos golpes en el mismo instante no dan un tempo infinito)
        if median <= 0:
            return MAX_BPM
        return clamp(60.0 / median)

    @property
    def taps(self) -> int:
        return len(self.times)
