"""Los límites del tempo, sus nombres y el tempo marcado a golpes."""

from __future__ import annotations

from py_metronome import tempo


def test_clamp():
    assert tempo.clamp(5) == tempo.MIN_BPM
    assert tempo.clamp(1000) == tempo.MAX_BPM
    assert tempo.clamp(119.6) == 120


def test_markings_cover_the_range_in_order():
    assert tempo.marking(tempo.MIN_BPM) == "Grave"
    assert tempo.marking(59) == "Largo"
    assert tempo.marking(60) == "Larghetto"
    assert tempo.marking(100) == "Andante"
    assert tempo.marking(120) == "Allegro"
    assert tempo.marking(tempo.MAX_BPM) == "Prestissimo"
    lows = [low for low, _ in tempo.MARKINGS]
    assert lows == sorted(lows) and lows[0] == tempo.MIN_BPM


def test_tap_steady():
    t = tempo.TapTempo()
    assert t.tap(10.0) is None
    for n in range(1, 6):
        bpm = t.tap(10.0 + n * 0.5)
    assert bpm == 120


def test_tap_ignores_one_uneven_tap():
    t = tempo.TapTempo()
    times = [0.0, 0.6, 1.2, 1.5, 2.4, 3.0]  # el cuarto golpe, adelantado
    for when in times:
        bpm = t.tap(when)
    assert bpm == 100


def test_tap_pause_starts_again():
    t = tempo.TapTempo()
    t.tap(0.0)
    t.tap(1.0)
    assert t.tap(10.0) is None
    assert t.taps == 1
    assert t.tap(10.25) == 240


def test_tap_limits():
    t = tempo.TapTempo()
    t.tap(0.0)
    assert t.tap(0.0) == tempo.MAX_BPM
    t = tempo.TapTempo()
    t.tap(0.0)
    assert t.tap(1.9) == 32
