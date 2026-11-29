"""Lo que las tres interfaces muestran igual: los nombres de las opciones, el resumen y la fila de pulsos."""

from __future__ import annotations

from . import tempo
from .interface import tr
from .settings import Settings

# Los textos de las listas, en inglés (las claves de su traducción)
SUBDIVISION_LABELS = {1: "No subdivision", 2: "Eighths", 3: "Triplets", 4: "Sixteenths"}
SOUND_LABELS = {"wood": "Wood", "woodblock": "Woodblock", "beep": "Beep", "click": "Click"}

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
    return ", ".join(parts)


def beat_row(beats: int, current: int | None) -> str:
    """The beats of the bar as marks, the CURRENT one (from 0) filled: "○ ● ○ ○"."""
    return " ".join(ON if i == current else OFF for i in range(beats))


def position(bar: int, beat: int) -> str:
    """Bar and beat counted from 1, as musicians count them: "3.2"."""
    return f"{bar + 1}.{beat + 1}"
