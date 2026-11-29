"""Lo que las tres interfaces muestran igual: los nombres de las opciones, el resumen y la fila de pulsos."""

from __future__ import annotations

import math
from dataclasses import replace

from . import settings as settings_mod
from . import sounds, tempo
from .interface import number, tr
from .settings import Settings

# Los textos de las listas, en inglés (las claves de su traducción)
SUBDIVISION_LABELS = {1: "No subdivision", 2: "Eighths", 3: "Triplets", 4: "Sixteenths"}
SOUND_LABELS = {"wood": "Wood", "woodblock": "Woodblock", "beep": "Beep", "click": "Click"}
ANIMATION_LABELS = {"pendulum": "Pendulum", "ball": "Bouncing ball", "sweep": "Sweep", "none": "No animation"}

# Beat marks: the one heard, and the others
ON, OFF = "●", "○"


def beats_text(beats: int) -> str:
    return tr("1 beat") if beats == 1 else tr("{count} beats", count=beats)


def bars_text(bars: int) -> str:
    return tr("1 bar") if bars == 1 else tr("{count} bars", count=bars)


def summary(s: Settings) -> str:
    """A line with the tempo and the bar: "120 BPM (Allegro), 4 beats, eighths"."""
    parts = [f"{s.bpm} BPM ({tempo.marking(s.bpm)})", beats_text(s.beats)]
    # sin subdivisión no se dice nada
    if s.subdivision > 1:
        parts.append(tr(SUBDIVISION_LABELS[s.subdivision]).lower())
    if not s.accent:
        parts.append(tr("no accent"))
    if s.boost:
        parts.append(boost_text(s))
    return ", ".join(parts)


def boost_text(s: Settings) -> str:
    """The boost as it is shown: "boost ×1.8"."""
    return tr("boost ×{factor}", factor=factor_text(s.boost_factor))


def volume_text(s: Settings) -> str:
    """The volume, with the boost if it is on: "80 %", "80 % ×1.8"."""
    text = f"{round(s.volume * 100)} %"
    return f"{text} ×{factor_text(s.boost_factor)}" if s.boost else text


def factor_text(factor: float) -> str:
    """A factor of the boost as the language writes it: "1.8" (or "1,8"), "2"."""
    return number(f"{factor:g}")


def beat_row(beats: int, current: int | None) -> str:
    """The beats of the bar as marks, the CURRENT one (from 0) filled: "○ ● ○ ○"."""
    return " ".join(ON if i == current else OFF for i in range(beats))


def position(bar: int, beat: int) -> str:
    """Bar and beat counted from 1, as musicians count them: "3.2"."""
    return f"{bar + 1}.{beat + 1}"


def step(s: Settings, key: str) -> Settings | None:
    """The settings after the key KEY (a name: "faster", "beats+"...), or None if the key changes none.
    (The same for the window, the terminal and the command line.)"""
    if key in ("slower", "faster", "slower10", "faster10"):
        delta = {"slower": -1, "faster": 1, "slower10": -10, "faster10": 10}[key]
        return replace(s, bpm=tempo.clamp(s.bpm + delta))
    if key == "beats+":
        return replace(s, beats=min(settings_mod.MAX_BEATS, s.beats + 1))
    if key == "beats-":
        return replace(s, beats=max(1, s.beats - 1))
    if key == "subdivision":
        subs = settings_mod.SUBDIVISIONS
        return replace(s, subdivision=subs[(subs.index(s.subdivision) + 1) % len(subs)])
    if key == "accent":
        return replace(s, accent=not s.accent)
    if key == "sound":
        return replace(s, sound=sounds.SOUNDS[(sounds.SOUNDS.index(s.sound) + 1) % len(sounds.SOUNDS)])
    if key == "boost":
        return replace(s, boost=not s.boost)
    if key == "show_beats":
        return replace(s, show_beats=not s.show_beats)
    if key in ("animation", "terminal_animation"):
        # (la de la ventana o la de la terminal: la siguiente de la lista)
        kinds = settings_mod.ANIMATIONS
        now = getattr(s, key)
        return replace(s, **{key: kinds[(kinds.index(now) + 1) % len(kinds)]})
    if key in ("louder", "softer"):
        # in steps of a tenth, kept within 0..1
        volume = round(s.volume + (0.1 if key == "louder" else -0.1), 2)
        return replace(s, volume=min(1.0, max(0.0, volume)))
    return None


# El péndulo: el ángulo mayor de la varilla, a cada lado (grados)
SWING = 30.0


class Swing:
    """Where the arm of the pendulum is, from -1 (left) to 1 (right). It reaches a side on each beat heard, and
    swings to the other one through the beat, slowing at the ends as a pendulum does; stopped, it stands up."""

    def __init__(self) -> None:
        self.side = -1
        self.beat: tuple[int, int] | None = None  # (compás, pulso) del último pulso oído

    def at(self, tick, phase: float) -> float:
        """The arm for TICK (the last click heard, or None if stopped) and PHASE (0 to 1 through its beat)."""
        if tick is None:
            # parado: de pie, y el primer pulso caerá a la izquierda
            self.side, self.beat = -1, None
            return 0.0
        beat = (tick.bar, tick.beat)
        if beat != self.beat:
            # Each new beat sends it from the side it reached to the other one
            if self.beat is not None:
                self.side = -self.side
            self.beat = beat
        return self.side * math.cos(math.pi * min(1.0, max(0.0, phase)))


def weight_height(bpm: int) -> float:
    """Where the weight sits on the rod, from 0 (by the pivot) to 1 (the top): high for a slow tempo, low for a
    fast one, as on a mechanical metronome (on a scale of ratios, as its marks are)."""
    return 1.0 - math.log(bpm / tempo.MIN_BPM) / math.log(tempo.MAX_BPM / tempo.MIN_BPM)


def bounce(phase: float) -> float:
    """The height of the bouncing ball through a beat, from 0 (on the beat, PHASE 0 or 1) to 1 (half way): a
    parabola, as a thrown ball goes."""
    p = min(1.0, max(0.0, phase))
    return 4.0 * p * (1.0 - p)


def hop(tick, beats: int, phase: float) -> tuple[float, float]:
    """Where the bouncing ball is: (beat it is over, counted with decimals from 0, and its height from 0 to 1). It
    leaves the beat heard and lands on the next one as it sounds; after the last beat of the bar it goes back to
    the first. Stopped (TICK None), it rests on the first."""
    if tick is None:
        return 0.0, 0.0
    here = tick.beat % max(1, beats)
    there = (here + 1) % max(1, beats)
    p = min(1.0, max(0.0, phase))
    return here + (there - here) * p, bounce(p)
