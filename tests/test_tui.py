"""La interfaz de terminal: las cifras grandes, las teclas, y el programa entero en una pseudoterminal."""

from __future__ import annotations

import curses
import json
import os
import pty
import select
import subprocess
import sys
import time

import pytest

from py_metronome import settings, tempo, tui
from py_metronome.engine import Tick
from py_metronome.settings import Settings


def test_big_digits():
    rows = tui.big("120")
    assert len(rows) == 5 and all(rows)
    assert tui.big("x") == [""] * 5
    # todas las cifras tienen su glifo
    assert all(len(tui.big(str(n))[0]) > 0 for n in range(10))


def test_wrap_keys():
    halves = ("space start/stop   t tap", "b beats   q quit")
    assert tui.wrap_keys(halves, 200) == ["space start/stop   t tap   b beats   q quit"]
    assert tui.wrap_keys(halves, 24) == ["space start/stop   t tap", "b beats   q quit"]


def test_box_layout_fits():
    assert tui.box_layout(4, 80) == (tui.BOX, tui.BOX + tui.GAP)
    for beats in range(1, 17):
        box, cell = tui.box_layout(beats, 40)
        assert box >= 1 and beats * cell - (cell - box) <= 40 or box == 1


def test_sub_row():
    assert tui.sub_row(1, 0) == ""
    assert tui.sub_row(3, 1) == "○ ● ○"


def test_arrows():
    """← → el tempo, ↑ ↓ el volumen, Re Pág y Av Pág el tempo de diez en diez."""
    names = {k: tui.KEYMAP[k] for k in (curses.KEY_LEFT, curses.KEY_RIGHT, curses.KEY_UP, curses.KEY_DOWN,
                                         curses.KEY_PPAGE, curses.KEY_NPAGE)}
    assert list(names.values()) == ["slower", "faster", "louder", "softer", "faster10", "slower10"]


@pytest.mark.parametrize("key,field,before,after", [
    ("faster", "bpm", 120, 121), ("slower10", "bpm", 120, 110), ("faster10", "bpm", 295, tempo.MAX_BPM),
    ("slower", "bpm", tempo.MIN_BPM, tempo.MIN_BPM), ("beats+", "beats", 16, 16), ("beats-", "beats", 1, 1),
    ("beats+", "beats", 4, 5), ("subdivision", "subdivision", 4, 1), ("accent", "accent", True, False),
    ("sound", "sound", "click", "wood"), ("louder", "volume", 0.95, 1.0), ("softer", "volume", 0.3, 0.2),
])
def test_step(key, field, before, after):
    s = Settings(**{field: before})
    assert getattr(tui.step(s, key), field) == after


def test_step_unknown():
    assert tui.step(Settings(), "nothing") is None


def read_until(fd: int, wanted: bytes, seconds: float = 10.0) -> bytes:
    """What the terminal shows until WANTED appears (or SECONDS pass)."""
    seen = b""
    end = time.monotonic() + seconds
    while time.monotonic() < end and wanted not in seen:
        ready, _, _ = select.select([fd], [], [], 0.1)
        if ready:
            try:
                seen += os.read(fd, 65536)
            except OSError:
                break
    return seen


def wait_reading(proc, fd: int, seconds: float = 10.0) -> int:
    """Waits for PROC to end while reading what it writes to the terminal FD. (On macOS a pseudo-terminal holds
    little: a program whose output is not read blocks, and never reads the q that ends it.)"""
    end = time.monotonic() + seconds
    while proc.poll() is None and time.monotonic() < end:
        read_until(fd, b"\x00never", 0.1)
    return proc.wait(timeout=max(0.1, end - time.monotonic()))


def test_whole_program_in_a_terminal(config_home):
    """py-metronome tui --paused in a pseudo-terminal: it draws, the keys change and save the settings, q quits.
    (Stopped, so that no sound card is needed.)"""
    main, child = pty.openpty()
    env = {**os.environ, "TERM": "xterm", "LINES": "30", "COLUMNS": "90", "XDG_CONFIG_HOME": str(config_home)}
    proc = subprocess.Popen([sys.executable, "-m", "py_metronome", "tui", "--paused", "--bpm", "100"],
                            stdin=child, stdout=child, stderr=child, env=env, close_fds=True)
    os.close(child)
    try:
        seen = read_until(main, b"Andante")
        assert b"py-metronome" in seen and b"stopped" in seen
        # → +1, Re Pág +10, ↑ más volumen, b un pulso más, s la subdivisión, a sin acento
        # (las flechas, en el modo de teclado de curses)
        seen = b""
        for key in (b"\x1bOC", b"\x1b[5~", b"\x1bOA", b"b", b"s", b"a"):
            os.write(main, key)
            seen += read_until(main, b"\x00never", 0.15)  # (leyendo mientras tanto: véase wait_reading)
        # (curses solo vuelve a escribir lo que cambió: se busca la línea de abajo, nueva entera)
        if b"no accent" not in seen:
            seen += read_until(main, b"no accent")
        assert b"5 beats" in seen and b"Eighths" in seen
        os.write(main, b"q")
        wait_reading(proc, main)
        assert proc.returncode == 0
    finally:
        if proc.poll() is None:
            proc.kill()
        os.close(main)
    saved = json.loads((config_home / "py-metronome" / "settings.json").read_text())
    assert (saved["bpm"], saved["beats"], saved["subdivision"], saved["accent"]) == (111, 5, 2, False)
    assert saved["volume"] == 0.9
    assert settings.load().bpm == 111


def test_v_is_boost():
    assert tui.KEYMAP[ord("v")] == "boost"
    assert tui.step(Settings(), "boost").boost is True


def test_pendulum_cells():
    """Upright, a column of Braille dots over the pivot; to a side, leaning that way; the weight where its height
    says, never off the rod."""
    up = tui.pendulum_cells(0.0, 1.0)
    assert up[0] == (0, 0, "┴", "pivot")
    # (el eje no lo tapa nada)
    assert all(r > 0 for r, _, _, part in tui.pendulum_cells(1.0, 0.0) if part != "pivot")
    rod = [c for c in up if c[3] == "rod"]
    assert all(dx == 0 and "\u2800" < ch <= "\u28ff" for _, dx, ch, _ in rod)
    assert max(r for r, _, _, _ in up) == tui.ROD
    assert up[-1][3] == "weight" and up[-1][0] >= tui.ROD - 1
    right, left = tui.pendulum_cells(1.0, 0.0), tui.pendulum_cells(-1.0, 0.0)
    assert max(dx for _, dx, _, _ in right) > 0 and max(dx for _, dx, _, _ in left) == 0
    assert min(dx for _, dx, _, _ in left) < 0
    assert right[-1][3] == "weight" and right[-1][0] <= 2
    # (cada celda de la varilla, contigua a otra: una línea sin huecos)
    cells = {(r, c) for r, c, _, _ in tui.pendulum_cells(0.6, 0.5)}
    assert all(any(abs(r - r2) <= 1 and abs(c - c2) <= 1 for r2, c2 in cells if (r2, c2) != (r, c)) for r, c in cells)
    assert tui.KEYMAP[ord("p")] == "terminal_animation"
    # (la de la terminal pasa a la siguiente; la de la ventana no cambia)
    s = tui.step(Settings(), "terminal_animation")
    assert (s.terminal_animation, s.animation) == ("progress", "pendulum")
    assert tui.step(Settings(terminal_animation="none"), "terminal_animation").terminal_animation == "pendulum"


def test_sweep_cells():
    """The marker moves by half cells, from one end of the track to the other."""
    assert tui.sweep_cells(10, -1.0) == [(0, "█")]
    assert tui.sweep_cells(10, 1.0) == [(9, "█")]
    # (en medio de diez celdas: media en la quinta y media en la sexta)
    assert tui.sweep_cells(10, 0.0) == [(4, "▐"), (5, "▌")]
    positions = [tui.sweep_cells(10, a / 50 - 1) for a in range(101)]
    assert len({tuple(p) for p in positions}) == 19  # todas las medias celdas


def test_ball_cells():
    """Two columns wide, by half rows: on the boxes at height 0, at the top at height 1."""
    assert tui.ball_cells(5.0, 0.0) == [(tui.FLIGHT - 1, 5, "▄"), (tui.FLIGHT - 1, 6, "▄")]
    assert tui.ball_cells(5.0, 1.0)[0] == (0, 5, "▀")
    assert len({tuple(tui.ball_cells(0.0, k / 20)) for k in range(21)}) == 2 * tui.FLIGHT


@pytest.mark.parametrize("animation", ["ball", "sweep", "pendulum", "progress", "flash", "conductor", "none"])
def test_each_animation_draws(config_home, animation):
    """py-metronome tui with each animation, in a pseudo-terminal: it draws and quits. (Stopped: no sound card.)"""
    main, child = pty.openpty()
    env = {**os.environ, "TERM": "xterm", "LINES": "24", "COLUMNS": "80", "XDG_CONFIG_HOME": str(config_home)}
    proc = subprocess.Popen([sys.executable, "-m", "py_metronome", "tui", "--paused", "--animation", animation],
                            stdin=child, stdout=child, stderr=child, env=env, close_fds=True)
    os.close(child)
    try:
        assert b"Allegro" in read_until(main, b"Allegro")
        os.write(main, b"q")
        wait_reading(proc, main)
        assert proc.returncode == 0
    finally:
        if proc.poll() is None:
            proc.kill()
        os.close(main)


def test_d_hides_the_marks_and_capitals_work():
    assert tui.KEYMAP[ord("d")] == tui.KEYMAP[ord("D")] == "show_beats"
    assert tui.KEYMAP[ord("P")] == "terminal_animation" and tui.KEYMAP[ord("V")] == "boost"
    assert tui.step(Settings(), "show_beats").show_beats is False


def test_progress_cells():
    assert tui.progress_cells(4, 0.0) == "    "
    assert tui.progress_cells(4, 1.0) == "████"
    assert tui.progress_cells(4, 0.5) == "██  "
    assert tui.progress_cells(4, 0.5625) == "██▎ "  # (dos celdas y un cuarto)


def test_flash_shade_fades():
    shades = [tui.flash_shade(g / 10) for g in range(10, -1, -1)]
    assert shades[0] == "█" and shades[-1] == " "
    assert [tui.SHADES.index(s) for s in shades] == sorted((tui.SHADES.index(s) for s in shades), reverse=True)


def test_conductor_cells():
    """The numbers of the beats where the hand marks them, inside the canvas; the hand a cluster of Braille dots,
    on the first beat down in the middle when it sounds."""
    cols, rows = tui.CANVAS
    cells = tui.conductor_cells(4, Tick(0, 0, 1, 0), 0.5)
    assert all(0 <= r < rows and 0 <= c < cols for r, c, _, _ in cells)
    assert sorted(ch for _, _, ch, part in cells if part == "beat") == ["1", "2", "3", "4"]
    assert all("\u2800" < ch <= "\u28ff" for _, _, ch, part in cells if part == "hand")
    on_one = tui.conductor_cells(4, Tick(0, 0, 0, 0), 0.0)
    one = next((r, c) for r, c, ch, part in tui.conductor_cells(4, Tick(0, 0, 1, 0), 0.5) if ch == "1")
    hand = [(r, c) for r, c, _, part in on_one if part == "hand"]
    assert one in hand and one[0] == rows - 1
    # (la mano se mueve de a poco: entre dos instantes cercanos cambia a lo sumo una celda)
    a = {(r, c) for r, c, _, p in tui.conductor_cells(4, Tick(0, 0, 1, 0), 0.40) if p == "hand"}
    b = {(r, c) for r, c, _, p in tui.conductor_cells(4, Tick(0, 0, 1, 0), 0.42) if p == "hand"}
    assert len(a ^ b) <= 6
