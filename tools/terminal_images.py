#!/usr/bin/env python3
"""Hace las imágenes de la interfaz de terminal y de la línea de comandos, en inglés y en español:

    uv run python tools/terminal_images.py

(tools/manual_images.py la llama también.) Escribe docs/img/tui_IDIOMA.png, docs/img/tui_ball_IDIOMA.png, docs/img/tui_conductor_IDIOMA.png y
docs/img/cli_IDIOMA.png, que usan los
manuales. La interfaz de terminal corre de verdad, en una pseudoterminal de 80 × 24 cuya pantalla lee pyte (un
emulador de terminal, de las dependencias de desarrollo), con un metrónomo que no suena y se queda en un pulso fijo.
De la línea de comandos, la línea de la terminal y la de la tubería salen de las funciones del programa mismo, y el
archivo WAV se escribe de verdad, en otro proceso. Luego Qt pinta cada celda con su color, como lo haría una terminal
oscura. La configuración del usuario no se lee ni se escribe (XDG_CONFIG_HOME apunta a una carpeta temporal). El
dibujo de la terminal es el de py-tuner.
"""

from __future__ import annotations

import fcntl
import os
import pty
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "img"
COLS, ROWS = 80, 24

# The colours of a dark terminal (the eight of ANSI, as most themes draw them; pyte calls yellow "brown")
BACKGROUND = "#1e2228"
FOREGROUND = "#d8dee9"
COLOURS = {"default": FOREGROUND, "black": "#3b4252", "red": "#e06c75", "green": "#98c379", "yellow": "#e5c07b", "brown": "#e5c07b",
           "blue": "#61afef", "magenta": "#c678dd", "cyan": "#56b6c2", "white": "#e5e9f0"}
PROMPT = "#61afef"
# La ayuda de las teclas sale atenuada en la terminal (pyte no guarda ese atributo): aquí, en gris
DIM = "#7f8794"

# Lo que muestran las imágenes: 96 BPM en 4/4 con corcheas, la segunda corchea del segundo pulso del compás 12
PICTURE = {"bpm": 96, "beats": 4, "subdivision": 2}
TICK = (0, 11, 1, 1)


def child(lang: str, animation: str) -> int:
    """In the pseudo-terminal: py-metronome tui with ANIMATION, with a metronome that stays on TICK (at the middle
    of its beat for the ball, high in its hop) and makes no sound."""
    sys.path.insert(0, str(ROOT / "src"))
    from py_metronome import interface, tui
    from py_metronome.engine import Metronome, Tick
    from py_metronome.settings import Settings

    class Frozen(Metronome):
        def start(self) -> None:
            self._stream = object()

        def stop(self) -> None:
            self._stream = None

        def current(self, now: float | None = None) -> Tick:
            return Tick(*TICK)

        def position(self, now: float | None = None) -> tuple[Tick, float]:
            # la segunda corchea del pulso: tres cuartos del camino del péndulo
            return Tick(*TICK), 0.45 if animation == "ball" else 0.75

    interface.use(lang)
    return tui.run(Settings(**PICTURE, terminal_animation=animation, language=lang), factory=Frozen)


def tui_screen(lang: str, env: dict, animation: str, seconds: float = 1.5):
    """The screen of the terminal interface after SECONDS: a pyte.Screen."""
    import pyte

    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    proc = subprocess.Popen([sys.executable, __file__, "--child", lang, animation], stdin=slave, stdout=slave, stderr=slave,
                            env={**env, "TERM": "xterm"})
    os.close(slave)
    screen = pyte.Screen(COLS, ROWS)
    stream = pyte.ByteStream(screen)
    end = time.monotonic() + seconds
    try:
        while time.monotonic() < end:
            ready, _, _ = select.select([master], [], [], 0.05)
            if ready:
                stream.feed(os.read(master, 65536))
        os.write(master, b"q")
        proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()
        os.close(master)
    return screen


def cells_of_screen(screen, dim_rows: int) -> list[list[tuple[str, str, bool]]]:
    """[[(character, colour, bold), ...] per row] of a pyte screen; the last DIM_ROWS rows (the help of the keys)
    in grey."""
    rows = []
    for y in range(screen.lines):
        line = screen.buffer[y]
        dim = y >= screen.lines - dim_rows
        rows.append([(line[x].data, DIM if dim else COLOURS.get(line[x].fg, FOREGROUND), line[x].bold)
                     for x in range(screen.columns)])
    return rows


def help_rows(lang: str) -> int:
    """How many rows the help of the keys takes at the bottom of the terminal interface, in LANG."""
    sys.path.insert(0, str(ROOT / "src"))
    from py_metronome import interface, tui

    interface.use(lang)
    try:
        return len(tui.wrap_keys(tuple(interface.tr(k) for k in tui.KEYS), COLS - 2))
    finally:
        interface.use("en")


def cells_of_text(lines: list[tuple[str, str]]) -> list[list[tuple[str, str, bool]]]:
    """The cells of plain LINES, each (text, colour)."""
    return [[(ch, colour, False) for ch in text] for text, colour in lines]


def paint(rows: list[list[tuple[str, str, bool]]], path: Path, columns: int) -> None:
    """ROWS drawn as a terminal window would show them, into PATH."""
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import (
        QColor,
        QFont,
        QFontMetricsF,
        QImage,
        QPainter,
        QPainterPath,
    )

    font = QFont("DejaVu Sans Mono")
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setPixelSize(17)
    bold = QFont(font)
    bold.setBold(True)
    metrics = QFontMetricsF(font)
    cw, ch = metrics.horizontalAdvance("M"), metrics.lineSpacing()
    pad, bar = 18.0, 30.0
    width, height = int(2 * pad + columns * cw), int(bar + 2 * pad + len(rows) * ch)
    img = QImage(width, height, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    frame = QPainterPath()
    frame.addRoundedRect(QRectF(0, 0, width, height), 10, 10)
    p.fillPath(frame, QColor(BACKGROUND))
    # la barra de la ventana, con sus tres botones
    p.fillRect(QRectF(0, 10, width, bar - 10), QColor("#2b3038"))
    top = QPainterPath()
    top.addRoundedRect(QRectF(0, 0, width, bar), 10, 10)
    p.fillPath(top, QColor("#2b3038"))
    for i, colour in enumerate(("#e06c75", "#e5c07b", "#98c379")):
        p.setBrush(QColor(colour))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(18 + 20 * i, bar / 2), 6, 6)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

    def cell(x: int, y: int) -> QRectF:
        # (bordes en píxeles enteros: dos celdas vecinas se tocan sin rendija)
        left, right = round(pad + x * cw), round(pad + (x + 1) * cw)
        top_, bottom = round(bar + pad + y * ch), round(bar + pad + (y + 1) * ch)
        return QRectF(left, top_, right - left, bottom - top_)

    for y, row in enumerate(rows):
        base = bar + pad + y * ch
        for x, (text, colour, strong) in enumerate(row):
            if not text.strip():
                continue
            if text in "█░":
                # Full blocks as painted cells; the light shade as a faint one
                fill = QColor(colour)
                if text == "░":
                    fill.setAlphaF(0.3)
                p.fillRect(cell(x, y), fill)
                continue
            p.setFont(bold if strong else font)
            p.setPen(QColor(colour))
            p.drawText(QPointF(pad + x * cw, base + metrics.ascent()), text)
    p.end()
    img.save(str(path))
    print(f"Wrote {path.relative_to(ROOT)}")


def cli_lines(lang: str, env: dict, tmp: Path) -> list[tuple[str, str]]:
    """Three runs of the command line, as typed and as answered: in a terminal (the last state of its line), in a
    pipe, and writing a WAV file."""
    sys.path.insert(0, str(ROOT / "src"))
    from py_metronome import cli, display, interface
    from py_metronome.engine import Tick
    from py_metronome.interface import tr
    from py_metronome.settings import Settings

    interface.use(lang)
    try:
        lines: list[tuple[str, str]] = []
        s = Settings(**PICTURE)
        lines.append(("$ py-metronome cli 96 -s 2", PROMPT))
        lines.append((display.summary(s) + "  " + tr("(←→ tempo, PgDn/PgUp ±10, ↓↑ volume, q or Ctrl+C to stop)"),
                      FOREGROUND))
        lines.append((cli.line(Tick(*TICK), s), FOREGROUND))
        lines.append(("", FOREGROUND))
        # en una tubería: una línea por pulso, de dos compases de tres
        waltz = Settings(bpm=96, beats=3)
        lines.append(("$ py-metronome cli 96 -n 3 --bars 2 | cat", PROMPT))
        lines.append((display.summary(waltz) + "  " + tr("(Ctrl+C to stop)"), FOREGROUND))
        lines += [(display.position(bar, beat), FOREGROUND) for bar in range(2) for beat in range(3)]
        lines.append(("", FOREGROUND))
        args = ["cli", "--wav", "clicks.wav", "--bars", "16", "--bpm", "100", "-s", "2"]
        done = subprocess.run([sys.executable, "-m", "py_metronome", *args, "--language", lang], cwd=tmp, env=env, check=True,
                              capture_output=True, text=True, timeout=60)
        lines.append(("$ py-metronome " + " ".join(args), PROMPT))
        lines += [(text, FOREGROUND) for text in done.stdout.rstrip("\n").splitlines()]
        return lines
    finally:
        interface.use("en")


def main() -> int:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])  # noqa: F841 (Qt pinta con una aplicación)
    with tempfile.TemporaryDirectory(prefix="py-metronome-terminal-") as tmp:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("LANG", "LC_"))}
        env.update(XDG_CONFIG_HOME=str(Path(tmp) / "config"), PYTHONPATH=str(ROOT / "src"))
        for lang in ("en", "es"):
            # La terminal con su animación de siempre, el barrido, y con la pelota
            for animation, name in (("sweep", f"tui_{lang}.png"), ("ball", f"tui_ball_{lang}.png"),
                                    ("conductor", f"tui_conductor_{lang}.png")):
                screen = tui_screen(lang, {**env, "LANGUAGE": lang}, animation)
                # (la ayuda de las teclas son las últimas filas: tantas como líneas le dé la interfaz misma)
                paint(cells_of_screen(screen, help_rows(lang)), OUT / name, COLS)
            lines = cli_lines(lang, {**env, "LANGUAGE": lang}, Path(tmp))
            paint(cells_of_text(lines), OUT / f"cli_{lang}.png", max(len(t) for t, _ in lines) + 1)
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        sys.exit(child(sys.argv[2], sys.argv[3]))
    sys.exit(main())
