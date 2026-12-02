"""La configuración del metrónomo, la misma para la ventana, la terminal y la línea de comandos.

Se guarda en JSON en $XDG_CONFIG_HOME/py-metronome/settings.json (por
omisión ~/.config/py-metronome/settings.json). Al leerla, un valor que
falte o no sirva se cambia por el de fábrica, sin error: un archivo editado a
mano nunca impide arrancar. (Como en py-tuner.)
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from . import interface, sounds, tempo

MAX_BEATS = 16
# Subdivisions of the beat: 1 none, 2 eighths, 3 triplets, 4 sixteenths
SUBDIVISIONS = (1, 2, 3, 4)
# Por cuánto puede multiplicar el sonido el refuerzo del volumen, y el de siempre (como en py-slowdown)
BOOSTS = (1.2, 1.5, 1.8, 2.0, 2.5, 3.0)
BOOST = 1.8
# Las animaciones que pueden acompañar a los pulsos en la ventana y en la terminal ("none": ninguna)
ANIMATIONS = ("pendulum", "ball", "sweep", "progress", "flash", "conductor", "none")


@dataclass
class Settings:
    """Everything the user can change.

    bpm: beats per minute. beats: beats in a bar (1 to 16). subdivision:
    clicks in each beat (1 to 4). accent: the first beat of the bar louder
    and higher. sound: wood, woodblock, beep or click. volume: 0 to 1. device: the
    output device (its number or part of its name; None: the default).
    boost: the volume boost on; boost_factor: how much it multiplies the
    sound (one of BOOSTS), the volume keeping its number.
    keep_awake: a very faint noise between the clicks, so that Bluetooth
    headphones do not fall asleep and swallow them. show_beats: the marks of
    the beats (circles, boxes, dots) shown. animation: the one shown
    in the window, terminal_animation: in the terminal (each one of
    ANIMATIONS: what looks best differs). language: of the
    interface ("en", "es"; "" follows the system's).
    """

    bpm: int = tempo.DEFAULT_BPM
    beats: int = 4
    subdivision: int = 1
    accent: bool = True
    sound: str = "wood"
    volume: float = 0.8
    boost: bool = False
    boost_factor: float = BOOST
    device: str | None = None
    keep_awake: bool = True
    show_beats: bool = True
    animation: str = "pendulum"
    terminal_animation: str = "sweep"
    language: str = ""

    def validated(self) -> Settings:
        """Una copia en la que cada valor que no sirve vuelve al de fábrica."""
        good = Settings()
        out = Settings(**asdict(self))

        def whole(low: int, high: int):
            # (un booleano es un int en Python: no vale como número)
            return lambda v: isinstance(v, int) and not isinstance(v, bool) and low <= v <= high

        checks = {
            "bpm": whole(tempo.MIN_BPM, tempo.MAX_BPM),
            "beats": whole(1, MAX_BEATS),
            "subdivision": lambda v: v in SUBDIVISIONS and not isinstance(v, bool),
            "accent": lambda v: isinstance(v, bool),
            "sound": lambda v: v in sounds.SOUNDS,
            "volume": lambda v: not isinstance(v, bool) and 0.0 <= float(v) <= 1.0,
            "boost": lambda v: isinstance(v, bool),
            "boost_factor": lambda v: not isinstance(v, bool) and float(v) in BOOSTS,
            "device": lambda v: v is None or isinstance(v, str),
            "keep_awake": lambda v: isinstance(v, bool),
            "show_beats": lambda v: isinstance(v, bool),
            "animation": lambda v: v in ANIMATIONS,
            "terminal_animation": lambda v: v in ANIMATIONS,
            "language": lambda v: v == "" or v in interface.names(),
        }
        for f in fields(Settings):
            try:
                ok = checks[f.name](getattr(out, f.name))
            except (TypeError, ValueError):
                ok = False
            if not ok:
                setattr(out, f.name, getattr(good, f.name))
        out.volume = round(float(out.volume), 2)
        out.boost_factor = float(out.boost_factor)
        return out

    def gain(self) -> float:
        """What the clicks are multiplied by: the volume, times the boost if it is on."""
        return self.volume * (self.boost_factor if self.boost else 1.0)

    def distorts(self) -> bool:
        """Whether the boost takes the loudest click (the accent, at full level) above what the card can play,
        where it is cut off."""
        return self.gain() > 1.0


def path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "py-metronome" / "settings.json"


def load(where: Path | None = None) -> Settings:
    """La configuración guardada, o la de fábrica si no la hay (o no se puede leer)."""
    where = where or path()
    try:
        data = json.loads(where.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict):
        return Settings()
    # unknown keys are left out
    known = {f.name for f in fields(Settings)}
    return Settings(**{k: v for k, v in data.items() if k in known}).validated()


def save(settings: Settings, where: Path | None = None) -> None:
    """Writes SETTINGS through a temporary file, so that a failure never leaves half a file."""
    where = where or path()
    where.parent.mkdir(parents=True, exist_ok=True)
    tmp = where.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(where)
