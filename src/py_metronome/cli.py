"""La línea de comandos: los pulsos en una línea que se reescribe, o la pista de golpes en un archivo WAV.

En una terminal, el compás y el pulso que suena se reescriben en su propia
línea, con el tempo y el volumen, y las flechas los cambian mientras suena
(← → el tempo, ↑ ↓ el volumen, Re Pág y Av Pág el tempo de diez en diez,
v el refuerzo del volumen),
solo por esa vez; en una tubería sale una línea por pulso ("3.2"). Con
--bars se para tras esos compases; con --wav no suena nada: los golpes se
escriben en el archivo.
"""

from __future__ import annotations

import contextlib
import os
import sys
import time
from typing import Self

from . import display
from .engine import Clicker, Metronome, Tick, write_wav
from .interface import number, tr
from .settings import Settings

# Bars written to a WAV file when --bars is not given
WAV_BARS = 8
# Cada cuánto mira la línea de comandos qué golpe suena (segundos)
POLL = 0.005


# What the keys send in a terminal (in its normal mode and in its application mode), by their name in
# display.step(); "quit" ends
SEQUENCES = {
    b"\x1b[C": "faster", b"\x1bOC": "faster", b"\x1b[D": "slower", b"\x1bOD": "slower",
    b"\x1b[A": "louder", b"\x1bOA": "louder", b"\x1b[B": "softer", b"\x1bOB": "softer",
    b"\x1b[5~": "faster10", b"\x1b[6~": "slower10",
    b"+": "louder", b"=": "louder", b"-": "softer", b"v": "boost", b"V": "boost", b"d": "show_beats",
    b"D": "show_beats", b"q": "quit", b"Q": "quit",
}


def line(tick: Tick, s: Settings) -> str:
    """The line of the terminal for TICK: the bar, the beats, the tempo and the volume."""
    # (sin las marcas de los pulsos, solo el compás)
    row = f"{display.beat_row(s.beats, tick.beat)}   " if s.show_beats else ""
    return f"{tr('bar')} {tick.bar + 1:>4}   {row}{s.bpm} BPM   {display.volume_text(s)}"


def parse_keys(data: bytes) -> list[str]:
    """The names of the keys in DATA, as a terminal sends them; what is not a key of ours is skipped."""
    names: list[str] = []
    # las secuencias largas primero, para que ESC [ C no se lea como ESC y otras cosas
    ordered = sorted(SEQUENCES, key=len, reverse=True)
    i = 0
    while i < len(data):
        for seq in ordered:
            if data.startswith(seq, i):
                names.append(SEQUENCES[seq])
                i += len(seq)
                break
        else:
            i += 1
    return names


class Keys:
    """The keys typed in the terminal FD while it plays, one by one, without echo and without Enter (Ctrl+C still
    works). A context manager: the terminal is put back as it was. (termios, tty and select are imported here:
    Windows has none of them, and uses WindowsKeys.)"""

    def __init__(self, fd: int) -> None:
        self.fd = fd
        self._saved = None

    def __enter__(self) -> Self:
        import termios
        import tty

        self._saved = termios.tcgetattr(self.fd)
        tty.setcbreak(self.fd)
        return self

    def __exit__(self, *exc) -> None:
        if self._saved is not None:
            import termios

            termios.tcsetattr(self.fd, termios.TCSADRAIN, self._saved)

    def read(self) -> list[str]:
        """The keys typed since the last call (it never waits)."""
        import select

        data = b""
        while select.select([self.fd], [], [], 0)[0]:
            chunk = os.read(self.fd, 64)
            if not chunk:
                break
            data += chunk
        return parse_keys(data)


# Lo que manda la consola de Windows tras el prefijo de una tecla especial (\x00 o \xe0), por su nombre
WINDOWS_KEYS = {"M": "faster", "K": "slower", "H": "louder", "P": "softer", "I": "faster10", "Q": "slower10"}


def parse_windows_keys(chars: list[str]) -> list[str]:
    """The names of the keys in CHARS, as msvcrt.getwch() gives them: a special key is a prefix and its code."""
    names: list[str] = []
    i = 0
    while i < len(chars):
        ch = chars[i]
        if ch in ("\x00", "\xe0") and i + 1 < len(chars):
            # (una flecha o Re Pág / Av Pág: el prefijo y su código)
            name = WINDOWS_KEYS.get(chars[i + 1])
            if name:
                names.append(name)
            i += 2
            continue
        names += parse_keys(ch.encode("utf-8", "ignore"))
        i += 1
    return names


class WindowsKeys:
    """The keys typed in the Windows console while it plays (msvcrt reads them one by one, without echo)."""

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        pass

    def read(self) -> list[str]:
        import msvcrt

        chars = []
        while msvcrt.kbhit():
            chars.append(msvcrt.getwch())
        return parse_windows_keys(chars)


def write(s: Settings, path: str, bars: int | None = None, out=None) -> int:
    """Writes BARS bars of clicks (WAV_BARS if None) to the WAV file PATH, without sound."""
    out = out or sys.stdout
    bars = WAV_BARS if bars is None else bars
    # (sin soplo ni silencio inicial: el archivo empieza en el primer golpe)
    clicker = Clicker(s, lead=0.0, keep_awake=False)
    samples = clicker.bars(bars)
    try:
        write_wav(path, samples, clicker.rate)
    except OSError as exc:
        print(f"py-metronome: {exc}", file=sys.stderr)
        return 1
    print(tr("{path}: {bars}, {seconds} s", path=path, bars=display.bars_text(bars),
             seconds=number(f"{len(samples) / clicker.rate:.2f}")), file=out)
    return 0


def run(s: Settings, bars: int | None = None, out=None, factory=Metronome, keys=None) -> int:
    """Plays until Ctrl+C (or q), or for BARS bars; FACTORY makes the metronome (the tests give their own). KEYS
    reads the keys typed (a Keys, or what the tests give); without it, the terminal's, when both the input and the
    output are a terminal."""
    out = out or sys.stdout
    tty = out.isatty()
    if keys is None and tty and sys.stdin.isatty():
        keys = WindowsKeys() if sys.platform == "win32" else Keys(sys.stdin.fileno())
    # In a pipe there are no keys: then the line says only how to stop
    hint = (tr("(←→ tempo, PgDn/PgUp ±10, ↓↑ volume, v boost, d dots, q or Ctrl+C to stop)") if keys
            else tr("(Ctrl+C to stop)"))
    print(display.summary(s) + "  " + hint, file=out, flush=True)
    metronome = factory(s, bars=bars)
    try:
        metronome.start()
    except Exception as exc:  # noqa: BLE001 (PortAudio levanta varios tipos)
        print("py-metronome: " + tr("cannot open the output: {error}", error=exc), file=sys.stderr)
        return 1
    last: Tick | None = None
    try:
        with keys if keys is not None else contextlib.nullcontext():
            while not metronome.finished():
                time.sleep(POLL)
                changed = False
                for name in keys.read() if keys is not None else ():
                    if name == "quit":
                        return 0
                    # un cambio solo por esta vez: la línea de comandos no guarda la configuración
                    s = display.step(s, name).validated()
                    metronome.configure(s)
                    changed = True
                tick = metronome.current()
                if tick is None:
                    continue
                # only the beats: the subdivisions do not change the line (unless a key changed it)
                if (tick.sub or tick == last) and not (tty and changed):
                    continue
                if not tick.sub:
                    last = tick
                if tty:
                    out.write("\r\x1b[2K" + line(tick, s))
                    out.flush()
                else:
                    print(display.position(tick.bar, tick.beat), file=out, flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        metronome.stop()
        if tty:
            out.write("\n")
    return 0
