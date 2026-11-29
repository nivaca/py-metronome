"""La línea de órdenes: los pulsos en una línea que se reescribe, o la pista de golpes en un archivo WAV.

En una terminal, el compás y el pulso que suena se reescriben en su propia
línea; en una tubería sale una línea por pulso ("3.2"). Con --bars se para
tras esos compases; con --wav no suena nada: los golpes se escriben en el
archivo.
"""

from __future__ import annotations

import sys
import time

from . import display
from .engine import Clicker, Metronome, Tick, write_wav
from .interface import number, tr
from .settings import Settings

# Bars written to a WAV file when --bars is not given
WAV_BARS = 8
# Cada cuánto mira la línea de órdenes qué golpe suena (segundos)
POLL = 0.005


def line(tick: Tick, s: Settings) -> str:
    """The line of the terminal for TICK: the bar and the beats."""
    return f"{tr('bar')} {tick.bar + 1:>4}   {display.beat_row(s.beats, tick.beat)}"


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


def run(s: Settings, bars: int | None = None, out=None, factory=Metronome) -> int:
    """Plays until Ctrl+C, or for BARS bars; FACTORY makes the metronome (the tests give their own)."""
    out = out or sys.stdout
    tty = out.isatty()
    print(display.summary(s) + "  " + tr("(Ctrl+C to stop)"), file=out, flush=True)
    metronome = factory(s, bars=bars)
    try:
        metronome.start()
    except Exception as exc:  # noqa: BLE001 (PortAudio levanta varios tipos)
        print("py-metronome: " + tr("cannot open the output: {error}", error=exc), file=sys.stderr)
        return 1
    last: Tick | None = None
    try:
        while not metronome.finished():
            time.sleep(POLL)
            tick = metronome.current()
            # only the beats: the subdivisions do not change the line
            if tick is None or tick.sub or tick == last:
                continue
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
