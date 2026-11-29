"""Lo que las tres interfaces muestran igual: los nombres de las opciones, el resumen y la fila de pulsos."""

from __future__ import annotations

from dataclasses import replace

from . import settings as settings_mod
from . import sounds, tempo
from .interface import number, tr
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
    if key in ("louder", "softer"):
        # in steps of a tenth, kept within 0..1
        volume = round(s.volume + (0.1 if key == "louder" else -0.1), 2)
        return replace(s, volume=min(1.0, max(0.0, volume)))
    return None
