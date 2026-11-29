"""Los límites del tempo, sus nombres y el tempo marcado a golpes."""

from __future__ import annotations

import pytest

from py_metronome import display, tempo
from py_metronome.engine import Tick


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


def test_swing_reaches_a_side_on_each_beat():
    """El brazo llega a un lado en cada pulso y cruza al otro durante el pulso; parado, de pie."""
    swing = display.Swing()
    assert swing.at(None, 0.0) == 0.0
    assert swing.at(Tick(0, 0, 0, 0), 0.0) == pytest.approx(-1.0)  # el primero, a la izquierda
    assert swing.at(Tick(0, 0, 0, 0), 0.5) == pytest.approx(0.0, abs=1e-9)
    # (una subdivisión no lo cambia de lado)
    assert swing.at(Tick(0, 0, 0, 1), 0.99) == pytest.approx(1.0, abs=1e-3)
    assert swing.at(Tick(0, 0, 1, 0), 0.0) == pytest.approx(1.0)
    assert swing.at(Tick(0, 0, 2, 0), 0.0) == pytest.approx(-1.0)
    assert swing.at(Tick(0, 0, 2, 0), 1.7) == pytest.approx(1.0)  # (la fase se queda en 0..1)
    assert swing.at(None, 0.0) == 0.0 and swing.side == -1


def test_weight_high_when_slow():
    assert display.weight_height(tempo.MIN_BPM) == pytest.approx(1.0)
    assert display.weight_height(tempo.MAX_BPM) == pytest.approx(0.0)
    assert display.weight_height(60) > display.weight_height(120)


def test_ball_hops_from_beat_to_beat():
    """La pelota sale del pulso oído y cae en el siguiente al sonar; tras el último, vuelve al primero."""
    assert display.hop(None, 4, 0.3) == (0.0, 0.0)
    assert display.hop(Tick(0, 0, 1, 0), 4, 0.0) == (1.0, 0.0)
    where, height = display.hop(Tick(0, 0, 1, 0), 4, 0.5)
    assert where == 1.5 and height == 1.0
    assert display.hop(Tick(0, 0, 3, 0), 4, 1.0) == (0.0, 0.0)  # de vuelta en el primero
    assert display.hop(Tick(0, 0, 0, 0), 1, 0.5)[0] == 0.0  # un solo pulso: salta en su sitio
    assert display.bounce(0.25) == 0.75


def test_progress_through_the_bar():
    assert display.progress(None, 4, 0.5) == 0.0
    assert display.progress(Tick(0, 0, 0, 0), 4, 0.0) == 0.0
    assert display.progress(Tick(0, 0, 2, 0), 4, 0.5) == 0.625
    assert display.progress(Tick(0, 0, 3, 0), 4, 1.0) == 1.0


@pytest.mark.parametrize("beats", [1, 2, 3, 4, 5, 6, 7, 12])
def test_conductor_pattern(beats):
    """One point per beat, the first down in the middle, the last up; the hand reaches each point on its beat,
    rises between them, and stays in the square."""
    points = display.conductor_points(beats)
    assert len(points) == beats and points[0] == (0.0, 0.9)
    if beats > 1:
        assert points[-1][1] < points[0][1]
    for b in range(beats):
        assert display.conductor_at(Tick(0, 0, b, 0), beats, 0.0) == pytest.approx(points[b])
        x, y = display.conductor_at(Tick(0, 0, b, 0), beats, 0.5)
        assert y < max(points[b][1], points[(b + 1) % beats][1]) and -1 <= x <= 1 and -1 <= y <= 1
    assert len(display.conductor_path(beats, steps=10)) == 10 * beats


def test_conductor_patterns_go_the_usual_ways():
    # en cuatro: abajo, izquierda, derecha, arriba; en tres: abajo, derecha, arriba
    four = display.conductor_points(4)
    assert four[1][0] < 0 < four[2][0]
    three = display.conductor_points(3)
    assert three[1][0] > 0
