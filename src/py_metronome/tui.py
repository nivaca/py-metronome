"""La interfaz de terminal a pantalla completa, con curses.

Muestra el tempo en cifras grandes, con su nombre italiano, y los pulsos del
compás como casillas, la que suena encendida; debajo, la subdivisión y el
número del compás. Con las teclas se arranca y se para, se cambia el tempo
(también marcándolo a golpes), el compás, la subdivisión, el acento, el
sonido y el volumen; cada cambio se guarda en la configuración. Las cifras
grandes son las de py-tuner.
"""

from __future__ import annotations

import curses
import time
from dataclasses import replace

from . import display, interface, sounds, tempo
from . import settings as settings_mod
from .engine import Metronome, Tick
from .interface import tr
from .settings import Settings

# La ayuda de las teclas (en inglés: las claves de su traducción)
KEYS = ("space start/stop   ←→ tempo ±1   ↑↓ tempo ±10   t tap",
        "b beats   s subdivision   a accent   k sound   +- volume   l language   q quit")

# The keys, one per row, for the README and the manual page (in English: the keys of their translation)
KEY_ROWS = (
    ("Space", "Start or stop"),
    ("← / →", "Slower / faster by 1 BPM"),
    ("↓ / ↑", "Slower / faster by 10 BPM"),
    ("t", "Tap the tempo (a few taps)"),
    ("b / B", "One beat more / fewer in the bar"),
    ("s", "The next subdivision: none, eighths, triplets, sixteenths"),
    ("a", "Accent the first beat, or not"),
    ("k", "The next sound: wood, woodblock, beep, click"),
    ("+ / -", "Louder / softer"),
    ("l", "The next language of the interface"),
    ("q", "Quit"),
)

# Cifras de cinco filas (las de py-tuner)
_FONT = {
    "0": [" ██ ", "█  █", "█  █", "█  █", " ██ "],
    "1": [" █ ", "██ ", " █ ", " █ ", "███"],
    "2": ["███ ", "   █", " ██ ", "█   ", "████"],
    "3": ["███ ", "   █", " ██ ", "   █", "███ "],
    "4": ["█  █", "█  █", "████", "   █", "   █"],
    "5": ["████", "█   ", "███ ", "   █", "███ "],
    "6": [" ██ ", "█   ", "███ ", "█  █", " ██ "],
    "7": ["████", "   █", "  █ ", " █  ", " █  "],
    "8": [" ██ ", "█  █", " ██ ", "█  █", " ██ "],
    "9": [" ██ ", "█  █", " ███", "   █", " ██ "],
}

# Width of a beat's box, and the space between two
BOX = 5
GAP = 2


def big(text: str) -> list[str]:
    """TEXT in the five-row block font (characters without a glyph are skipped)."""
    rows = [""] * 5
    for ch in text:
        glyph = _FONT.get(ch)
        if glyph is None:
            continue
        width = max(len(g) for g in glyph)
        for i in range(5):
            rows[i] += glyph[i].ljust(width) + " "
    return [r.rstrip() for r in rows]


def wrap_keys(halves: tuple[str, ...] | list[str], width: int) -> list[str]:
    """The help of the keys in as few lines of WIDTH as it fits, never breaking one key from what it does
    (the items are separated by three spaces). (As in py-tuner.)"""
    items = [item for half in halves for item in half.split("   ") if item]
    lines: list[str] = []
    for item in items:
        if lines and len(lines[-1]) + 3 + len(item) <= width:
            lines[-1] += "   " + item
        else:
            lines.append(item)
    return lines


def box_layout(beats: int, width: int) -> tuple[int, int]:
    """(box width, columns per beat) so that BEATS boxes fit in WIDTH: narrower boxes on a narrow screen."""
    box, gap = BOX, GAP
    while box > 1 and beats * (box + gap) - gap > width:
        box -= 1
        gap = 1
    return box, box + gap


def sub_row(subdivision: int, current: int | None) -> str:
    """The clicks of one beat, the one heard filled ("● ○ ○" for triplets); empty without subdivision."""
    if subdivision <= 1:
        return ""
    return display.beat_row(subdivision, current)


def step(s: Settings, key: str) -> Settings | None:
    """The settings after the key KEY (a name: "faster", "beats+"...), or None if the key changes none."""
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
    if key in ("louder", "softer"):
        # in steps of a tenth, kept within 0..1
        volume = round(s.volume + (0.1 if key == "louder" else -0.1), 2)
        return replace(s, volume=min(1.0, max(0.0, volume)))
    return None


# Las teclas de curses y de letras, por su nombre en step()
KEYMAP = {
    curses.KEY_LEFT: "slower", curses.KEY_RIGHT: "faster", curses.KEY_DOWN: "slower10", curses.KEY_UP: "faster10",
    ord("b"): "beats+", ord("B"): "beats-", ord("s"): "subdivision", ord("a"): "accent", ord("k"): "sound",
    ord("+"): "louder", ord("="): "louder", ord("-"): "softer",
}


class App:
    def __init__(self, screen, s: Settings, factory=Metronome) -> None:
        self.screen = screen
        self.s = s
        self.factory = factory
        self.metronome: Metronome | None = None
        self.tapper = tempo.TapTempo()
        self.message = ""
        curses.curs_set(0)
        screen.nodelay(True)
        screen.keypad(True)
        self.colors = curses.has_colors()
        if self.colors:
            curses.start_color()
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_YELLOW, -1)
            curses.init_pair(2, curses.COLOR_GREEN, -1)
            curses.init_pair(3, curses.COLOR_CYAN, -1)

    @property
    def playing(self) -> bool:
        return self.metronome is not None

    def start(self) -> None:
        metronome = self.factory(self.s)
        try:
            metronome.start()
        except Exception as exc:  # noqa: BLE001 (PortAudio levanta varios tipos)
            self.message = tr("cannot open the output: {error}", error=exc)
            return
        self.metronome = metronome
        self.message = ""

    def stop(self) -> None:
        if self.metronome is not None:
            self.metronome.stop()
            self.metronome = None

    def change(self, new: Settings) -> None:
        new = new.validated()
        self.s = new
        if self.metronome is not None:
            self.metronome.configure(new)
        settings_mod.save(new)

    def key(self, ch: int) -> bool:
        """Acts on one key; False to quit."""
        if ch in (ord("q"), ord("Q")):
            return False
        if ch == ord(" "):
            if self.playing:
                self.stop()
            else:
                self.start()
        elif ch in (ord("t"), ord("T")):
            bpm = self.tapper.tap()
            self.message = tr("tap again") if bpm is None else tr("tapped: {bpm} BPM", bpm=bpm)
            if bpm is not None:
                self.change(replace(self.s, bpm=bpm))
        elif ch == ord("l"):
            codes = list(interface.names())
            now = interface.current()
            code = codes[(codes.index(now) + 1) % len(codes)] if now in codes else codes[0]
            interface.use(code)
            self.change(replace(self.s, language=code))
        elif ch in KEYMAP:
            new = step(self.s, KEYMAP[ch])
            if new is not None:
                self.change(new)
        return True

    def put(self, y: int, x: int, text: str, attr: int = 0) -> None:
        h, w = self.screen.getmaxyx()
        if 0 <= y < h and x < w:
            try:
                self.screen.addstr(y, max(0, x), text[: max(0, w - max(0, x) - 1)], attr)
            except curses.error:
                pass

    def centre(self, y: int, text: str, attr: int = 0) -> None:
        _, w = self.screen.getmaxyx()
        self.put(y, (w - len(text)) // 2, text, attr)

    def pair(self, n: int) -> int:
        return curses.color_pair(n) if self.colors else 0

    def draw(self) -> None:
        s = self.s
        tick: Tick | None = self.metronome.current() if self.metronome is not None else None
        scr = self.screen
        scr.erase()
        h, w = scr.getmaxyx()
        self.put(0, 1, "py-metronome", curses.A_BOLD)
        state = tr("playing") if self.playing else tr("stopped")
        self.put(0, 15, state, self.pair(2) | curses.A_BOLD if self.playing else 0)
        y = 2
        # el tempo, en grande, y su nombre
        rows = big(str(s.bpm))
        # (el bloque entero centrado, no cada fila por su cuenta)
        x = (w - max(len(r) for r in rows)) // 2
        for row in rows:
            self.put(y, x, row, curses.A_BOLD)
            y += 1
        self.centre(y + 1, f"BPM  ·  {tempo.marking(s.bpm)}")
        y += 3
        # Una casilla por pulso: la que suena, llena; el acento, en otro color
        box, cell = box_layout(s.beats, w - 2)
        x0 = max(1, (w - (s.beats * cell - (cell - box))) // 2)
        current = tick.beat if tick is not None else None
        for i in range(s.beats):
            lit = i == current
            accent = i == 0 and s.accent
            attr = (self.pair(1) if accent else self.pair(3)) | (curses.A_BOLD if lit else 0)
            fill = "█" if lit else "░"
            for dy in range(2):
                self.put(y + dy, x0 + i * cell, fill * box, attr)
            label = str(i + 1)
            self.put(y + 2, x0 + i * cell + (box - len(label)) // 2, label, attr)
        y += 4
        subs = sub_row(s.subdivision, tick.sub if tick is not None else None)
        if subs:
            self.centre(y, subs, self.pair(3))
        y += 1
        if tick is not None:
            self.centre(y, f"{tr('bar')} {tick.bar + 1}")
        y += 2
        extra = [display.beats_text(s.beats), tr(display.SUBDIVISION_LABELS[s.subdivision]),
                 tr("accent") if s.accent else tr("no accent"), tr(display.SOUND_LABELS[s.sound]),
                 tr("volume {percent} %", percent=round(s.volume * 100))]
        self.centre(y, "  ·  ".join(extra))
        y += 2
        if self.message:
            self.centre(y, self.message, self.pair(1))
        # the help of the keys, at the bottom
        help_lines = wrap_keys(tuple(tr(k) for k in KEYS), max(20, w - 2))
        for i, text in enumerate(help_lines):
            self.put(h - len(help_lines) + i, 1, text, curses.A_DIM)
        scr.refresh()

    def loop(self) -> None:
        try:
            while True:
                ch = self.screen.getch()
                while ch != -1:
                    if not self.key(ch):
                        return
                    ch = self.screen.getch()
                self.draw()
                time.sleep(0.01)
        finally:
            self.stop()


def run(s: Settings, factory=Metronome, start: bool = True) -> int:
    """The terminal interface, until q; it starts playing at once unless START is False."""

    def main(screen) -> None:
        app = App(screen, s, factory)
        if start:
            app.start()
        app.loop()

    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    except curses.error as exc:
        print("py-metronome: " + tr("the terminal cannot show the interface: {error}", error=exc))
        return 1
    return 0
