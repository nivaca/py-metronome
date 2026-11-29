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
import math
import time
from dataclasses import replace

from . import display, interface, tempo
from . import settings as settings_mod
from .display import step
from .engine import Metronome
from .interface import tr
from .settings import Settings

# La ayuda de las teclas (en inglés: las claves de su traducción)
KEYS = ("space start/stop   ←→ tempo ±1   PgDn/PgUp tempo ±10   ↓↑ volume   t tap",
        "b beats   s subdivision   a accent   k sound   v boost   p animation   d dots   l language   q quit")

# The keys, one per row, for the README and the manual page (in English: the keys of their translation)
KEY_ROWS = (
    ("Space", "Start or stop"),
    ("← / →", "Slower / faster by 1 BPM"),
    ("PgDn / PgUp", "Slower / faster by 10 BPM"),
    ("↓ / ↑", "Softer / louder"),
    ("t", "Tap the tempo (a few taps)"),
    ("b / B", "One beat more / fewer in the bar"),
    ("s", "The next subdivision: none, eighths, triplets, sixteenths"),
    ("a", "Accent the first beat, or not"),
    ("k", "The next sound: wood, woodblock, cowbell, claves, hi-hat, beep, click"),
    ("+ / -", "Louder / softer, as ↑ / ↓"),
    ("v", "The volume boost, on or off"),
    ("p", "The next animation: pendulum, ball, sweep, progress, flash, conductor, none"),
    ("d", "Show or hide the marks of the beats"),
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


# El péndulo: filas de la varilla sobre la de su eje
ROD = 6
# Braille dots: each cell has two columns and four rows of them, square on most fonts; the bit of each dot
# (column, row from the top), from U+2800
DOT_BITS = {(0, 0): 0x01, (0, 1): 0x02, (0, 2): 0x04, (1, 0): 0x08, (1, 1): 0x10, (1, 2): 0x20,
            (0, 3): 0x40, (1, 3): 0x80}


def pendulum_cells(arm: float, weight: float, rows: int = ROD) -> list[tuple[int, int, str, str]]:
    """The pendulum in the cells of a terminal, for ARM (-1 left to 1 right) and WEIGHT (0 by the pivot to 1 at
    the top): [(row up from the pivot, column from it, character, part)], part being "pivot", "rod" or "weight".
    The rod is a line of Braille dots (four to a row, two to a column), two dots wide, smooth at any slant."""
    angle = math.radians(arm * display.SWING)
    length = rows * 4  # en puntos, que son cuadrados
    masks: dict[tuple[int, int], int] = {}
    steps = length * 2
    for i in range(1, steps + 1):
        d = length * i / steps
        # (el eje está en el punto izquierdo de su celda; y, en puntos hacia arriba desde el borde de su fila)
        # (nunca en la fila del eje, que tiene su propio signo)
        gx, gy = round(d * math.sin(angle)), max(0, round(d * math.cos(angle)) - 1)
        # (dos puntos de ancho: con uno solo, la varilla se veía punteada y delgada)
        for x in (gx, gx + 1):
            cell = (1 + gy // 4, x // 2)
            masks[cell] = masks.get(cell, 0) | DOT_BITS[(x % 2, 3 - gy % 4)]
    # The weight: a solid block on the rod, where the tempo puts it
    y = max(0, round(length * (0.25 + 0.7 * weight) * math.cos(angle)) - 1)
    x = round(length * (0.25 + 0.7 * weight) * math.sin(angle))
    weight_cell = (1 + y // 4, x // 2)
    cells = [(0, 0, "┴", "pivot")]
    for (up, col), mask in sorted(masks.items()):
        if (up, col) != weight_cell:
            cells.append((up, col, chr(0x2800 + mask), "rod"))
    cells.append((*weight_cell, "█", "weight"))
    return cells


def sweep_cells(width: int, arm: float) -> list[tuple[int, str]]:
    """The marker of the sweep in a track WIDTH cells wide, for ARM (-1 left to 1 right): [(column, character)].
    It moves by half cells: a full block on a cell, or the right half of one and the left half of the next."""
    halves = 2 * (max(1, width) - 1)
    q = round((min(1.0, max(-1.0, arm)) + 1) / 2 * halves)
    if q % 2 == 0:
        return [(q // 2, "█")]
    return [((q - 1) // 2, "▐"), ((q + 1) // 2, "▌")]


# The bouncing ball: rows of its flight above the boxes, each one two heights (the lower and the upper half)
FLIGHT = 3


def ball_cells(column: float, height: float, rows: int = FLIGHT) -> list[tuple[int, int, str]]:
    """The ball, two columns wide (about round in a terminal), its left edge at COLUMN and HEIGHT from 0 (just
    above the boxes) to 1 (the top): [(row from the top of its flight, column, character)]. It moves by half
    rows."""
    level = round(min(1.0, max(0.0, height)) * (2 * rows - 1))
    row = rows - 1 - level // 2
    # (la mitad de abajo de su fila, o la de arriba)
    ch = "▄" if level % 2 == 0 else "▀"
    x = round(column)
    return [(row, x, ch), (row, x + 1, ch)]


# Eighths of a cell, filled from the left (for the bar of progress)
EIGHTHS = " ▏▎▍▌▋▊▉█"


def progress_cells(width: int, fraction: float) -> str:
    """A bar WIDTH cells wide, filled to FRACTION (0 to 1) by eighths of a cell, the rest blank."""
    eighths = round(min(1.0, max(0.0, fraction)) * width * 8)
    full, part = divmod(eighths, 8)
    text = "█" * full + (EIGHTHS[part] if part and full < width else "")
    return text.ljust(width)


# The shades of the flash, from out to full
SHADES = " ░▒▓█"


def flash_shade(glow: float) -> str:
    """The character of the flash for GLOW (1 as the beat sounds, 0 when the next is due)."""
    return SHADES[min(len(SHADES) - 1, int(min(1.0, max(0.0, glow)) ** 2 * len(SHADES)))]


# The conductor's pattern in the terminal: a canvas of Braille dots this many cells across and down
CANVAS = (12, 6)


def conductor_cells(beats: int, tick, phase: float, cols: int = CANVAS[0],
                    rows: int = CANVAS[1]) -> list[tuple[int, int, str, str]]:
    """The conductor's pattern for BEATS in a canvas of COLS × ROWS cells: [(row, column, character, part)]. The
    beats are their numbers, where the hand marks them ("beat"); the hand is a small cluster of Braille dots
    ("hand"), so that it moves by quarters of a cell and not by whole cells. (An outline of the pattern in dots
    was tried and looked coarse: a terminal has too few of them.)"""
    left, top, right, bottom = display.conductor_fit(beats)
    # en puntos: dos por columna, cuatro por fila, que son cuadrados
    scale = min((2 * cols - 3) / max(0.1, right - left), (4 * rows - 3) / max(0.1, bottom - top))
    ox = (2 * cols - 1) / 2 - (left + right) / 2 * scale
    oy = (4 * rows - 1) / 2 - (top + bottom) / 2 * scale

    def dot(x: float, y: float) -> tuple[int, int]:
        return (min(2 * cols - 1, max(0, round(ox + x * scale))), min(4 * rows - 1, max(0, round(oy + y * scale))))

    cells: dict[tuple[int, int], tuple[str, str]] = {}
    for k, (x, y) in enumerate(display.conductor_points(beats)):
        gx, gy = dot(x, y)
        cells[(gy // 4, gx // 2)] = (str((k + 1) % 10), "beat")
    # The hand: a square of three by three dots around its place, in as many cells as it touches
    hx, hy = dot(*display.conductor_at(tick, beats, phase))
    masks: dict[tuple[int, int], int] = {}
    for dx, dy in ((i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
        gx, gy = hx + dx, hy + dy
        if 0 <= gx < 2 * cols and 0 <= gy < 4 * rows:
            cell = (gy // 4, gx // 2)
            masks[cell] = masks.get(cell, 0) | DOT_BITS[(gx % 2, gy % 4)]
    for cell, mask in masks.items():
        cells[cell] = (chr(0x2800 + mask), "hand")
    return [(r, c, ch, part) for (r, c), (ch, part) in sorted(cells.items())]


def sub_row(subdivision: int, current: int | None) -> str:
    """The clicks of one beat, the one heard filled ("● ○ ○" for triplets); empty without subdivision."""
    if subdivision <= 1:
        return ""
    return display.beat_row(subdivision, current)


# Las teclas de curses y de letras, por su nombre en step()
KEYMAP = {
    # (las flechas: ← → el tempo, ↑ ↓ el volumen; Re Pág y Av Pág, el tempo de diez en diez)
    curses.KEY_LEFT: "slower", curses.KEY_RIGHT: "faster", curses.KEY_DOWN: "softer", curses.KEY_UP: "louder",
    curses.KEY_NPAGE: "slower10", curses.KEY_PPAGE: "faster10",
    ord("b"): "beats+", ord("B"): "beats-", ord("s"): "subdivision", ord("a"): "accent", ord("k"): "sound",
    ord("+"): "louder", ord("="): "louder", ord("-"): "softer", ord("v"): "boost",
    # (también en mayúscula: la P y la V de la ventana)
    ord("p"): "terminal_animation", ord("P"): "terminal_animation", ord("V"): "boost",
    ord("d"): "show_beats", ord("D"): "show_beats",
}


class App:
    def __init__(self, screen, s: Settings, factory=Metronome) -> None:
        self.screen = screen
        self.s = s
        self.factory = factory
        self.metronome: Metronome | None = None
        self.tapper = tempo.TapTempo()
        self.swing = display.Swing()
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
            # (el volumen, en rojo, cuando el refuerzo lo lleva a distorsionar)
            curses.init_pair(4, curses.COLOR_RED, -1)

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
        tick, phase = self.metronome.position() if self.metronome is not None else (None, 0.0)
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
        width = max(len(r) for r in rows)
        x = (w - width) // 2
        for row in rows:
            self.put(y, x, row, curses.A_BOLD)
            y += 1
        # El péndulo, a la derecha de las cifras, con su eje en la fila del nombre del tempo, si cabe entero
        arm = self.swing.at(tick, phase)
        # (a cada lado llega a media fila por fila de alto: ROD / 2 columnas)
        pivot_x = x + width + 6 + ROD // 2
        anim = s.terminal_animation
        # El gesto del director, a la derecha de las cifras, si cabe
        canvas_x = x + width + 5
        if anim == "conductor" and canvas_x + CANVAS[0] < w - 1:
            lit = tick is not None
            colour = self.pair(1) if lit and tick.beat % max(1, s.beats) == 0 and s.accent else self.pair(3)
            for row, col, ch, part in conductor_cells(s.beats, tick, phase):
                attr = colour | curses.A_BOLD if part == "hand" else curses.A_DIM
                self.put(2 + row, canvas_x + col, ch, attr)
        if anim == "pendulum" and pivot_x + ROD // 2 + 1 < w - 1 and y + 1 - ROD >= 1:
            lit = tick is not None
            colour = self.pair(1) if lit and tick.beat == 0 and s.accent else self.pair(3)
            for dy, dx, ch, part in pendulum_cells(arm, display.weight_height(s.bpm)):
                attr = colour | (curses.A_BOLD if lit else 0) if part == "weight" else 0
                self.put(y + 1 - dy, pivot_x + dx, ch, attr)
        # Con la pelota, el nombre del tempo sube una fila y las casillas bajan dos: arriba de ellas va su vuelo
        if anim in ("ball", "flash"):
            self.centre(y, f"BPM  ·  {tempo.marking(s.bpm)}")
            y += 1 + FLIGHT
        else:
            self.centre(y + 1, f"BPM  ·  {tempo.marking(s.bpm)}")
            y += 3
        # Una casilla por pulso: la que suena, llena; el acento, en otro color
        box, cell = box_layout(s.beats, w - 2)
        x0 = max(1, (w - (s.beats * cell - (cell - box))) // 2)
        current = tick.beat if tick is not None else None
        lit = tick is not None
        colour = self.pair(1) if lit and tick.beat == 0 and s.accent else self.pair(3)
        if anim == "ball":
            # de la casilla del pulso oído a la siguiente, centrada sobre cada una
            where, height = display.hop(tick, s.beats, phase)
            for row, col, ch in ball_cells(x0 + where * cell + box / 2 - 1, height):
                self.put(y - FLIGHT + row, col, ch, colour | curses.A_BOLD)
        elif anim == "flash":
            # Una franja sobre las casillas que se enciende con el pulso y se apaga con él (el acento, más)
            span = s.beats * cell - (cell - box)
            glow = (1.0 - phase) if lit else 0.0
            if lit and not (tick.beat == 0 and s.accent):
                glow *= 0.75
            for row in range(FLIGHT - 1):
                self.put(y - FLIGHT + row, x0, flash_shade(glow) * span, colour | curses.A_BOLD)
        elif anim == "progress":
            # La barra del compás, en la fila de encima de las casillas y tan ancha como ellas
            span = s.beats * cell - (cell - box)
            self.put(y - 1, x0, progress_cells(span, display.progress(tick, s.beats, phase)), colour)
        elif anim == "sweep":
            # La pista, en la fila de encima de las casillas y tan ancha como ellas; sus extremos se encienden
            span = s.beats * cell - (cell - box)
            self.put(y - 1, x0, "─" * span, curses.A_DIM)
            side = self.swing.side
            for end, x_end in ((-1, x0), (1, x0 + span - 1)):
                on = lit and end == side
                self.put(y - 1, x_end, "┃", colour | curses.A_BOLD if on else curses.A_DIM)
            # (el marcador, por dentro de los extremos)
            for col, ch in sweep_cells(span - 2, arm):
                self.put(y - 1, x0 + 1 + col, ch, colour | (curses.A_BOLD if lit else 0))
        for i in range(s.beats):
            if not s.show_beats:
                # Sin las marcas de los pulsos: si salta la pelota, un trazo tenue donde cae
                if anim == "ball":
                    self.put(y, x0 + i * cell, "─" * box, curses.A_DIM)
                continue
            lit = i == current
            accent = i == 0 and s.accent
            attr = (self.pair(1) if accent else self.pair(3)) | (curses.A_BOLD if lit else 0)
            fill = "█" if lit else "░"
            for dy in range(2):
                self.put(y + dy, x0 + i * cell, fill * box, attr)
            label = str(i + 1)
            self.put(y + 2, x0 + i * cell + (box - len(label)) // 2, label, attr)
        y += 4
        subs = sub_row(s.subdivision, tick.sub if tick is not None else None) if s.show_beats else ""
        if subs:
            self.centre(y, subs, self.pair(3))
        y += 1
        if tick is not None:
            self.centre(y, f"{tr('bar')} {tick.bar + 1}")
        y += 2
        extra = [display.beats_text(s.beats), tr(display.SUBDIVISION_LABELS[s.subdivision]),
                 tr("accent") if s.accent else tr("no accent"), tr(display.SOUND_LABELS[s.sound])]
        volume = tr("volume {percent} %", percent=round(s.volume * 100))
        if s.boost:
            volume += f" ×{display.factor_text(s.boost_factor)}"
        # La línea, centrada entera; el volumen, en rojo si el refuerzo lo hace distorsionar
        head = "  ·  ".join(extra) + "  ·  "
        x = max(0, (w - len(head) - len(volume)) // 2)
        self.put(y, x, head)
        self.put(y, x + len(head), volume, self.pair(4) | curses.A_BOLD if s.distorts() else 0)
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
