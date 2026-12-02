"""La línea de comandos: las opciones, el archivo WAV y los pulsos que salen, línea a línea o en una sola."""

from __future__ import annotations

import io
import subprocess
import sys
import wave
from pathlib import Path

import pytest
from conftest import BrokenMetronome, FakeMetronome

from py_metronome import app, cli, engine, interface, settings
from py_metronome.engine import Tick
from py_metronome.settings import Settings


class Tty(io.StringIO):
    def isatty(self) -> bool:
        return True


def test_wav(tmp_path, capsys):
    path = tmp_path / "clicks.wav"
    assert app.main(["cli", "--wav", str(path), "--bars", "2", "--bpm", "120", "--beats", "3"]) == 0
    with wave.open(str(path)) as w:
        frames, rate = w.getnframes(), w.getframerate()
    # seis pulsos de medio segundo y el sonido del último
    assert frames == 6 * rate // 2 + int(0.06 * rate)
    assert "2 bars, 3.06 s" in capsys.readouterr().out


def test_wav_default_bars_and_bad_path(tmp_path, capsys):
    path = tmp_path / "eight.wav"
    assert app.main(["cli", "200", "--wav", str(path)]) == 0
    assert f"{cli.WAV_BARS} bars" in capsys.readouterr().out
    assert app.main(["cli", "--wav", str(tmp_path / "no" / "such" / "x.wav")]) == 1


def test_pipe_prints_each_beat():
    out = io.StringIO()
    s = Settings(bpm=300, beats=3, subdivision=2, keep_awake=False)
    assert cli.run(s, bars=2, out=out, factory=FakeMetronome) == 0
    lines = out.getvalue().splitlines()
    assert "300 BPM (Prestissimo), 3 beats, eighths" in lines[0]
    # solo los pulsos, no las subdivisiones
    assert lines[1:] == ["1.1", "1.2", "1.3", "2.1", "2.2", "2.3"]


def test_terminal_rewrites_one_line():
    out = Tty()
    assert cli.run(Settings(bpm=300, beats=2), bars=1, out=out, factory=FakeMetronome) == 0
    text = out.getvalue()
    assert text.count("\r\x1b[2K") == 2
    assert "bar    1   ● ○" in text and "bar    1   ○ ●" in text
    assert text.endswith("\n")


def test_no_output(capsys):
    assert cli.run(Settings(), out=io.StringIO(), factory=BrokenMetronome) == 1
    assert "cannot open the output: no output device" in capsys.readouterr().err


@pytest.mark.parametrize("argv,message", [
    (["cli", "--bpm", "5"], "the tempo must be from 20 to 300 BPM, not 5"),
    (["cli", "90", "--bpm", "100"], "the tempo is given twice"),
    (["cli", "--beats", "17"], "--beats must be from 1 to 16"),
    (["cli", "--volume", "101"], "--volume must be from 0 to 100"),
    (["cli", "--bars", "0"], "--bars must be 1 or more"),
    (["tui", "--bars", "2"], "--bars and --wav are for cli"),
])
def test_bad_options(argv, message, capsys):
    with pytest.raises(SystemExit) as exit_:
        app.main(argv)
    assert exit_.value.code == 2
    assert message in capsys.readouterr().err


def test_options_override_and_save():
    args = app.parser().parse_args(["cli", "72", "-n", "6", "-s", "3", "--no-accent", "--sound", "beep", "-v",
                                    "50", "-d", "2", "--no-keep-awake"])
    s = app.apply(args, Settings())
    assert (s.bpm, s.beats, s.subdivision, s.accent, s.sound, s.volume, s.device, s.keep_awake) == (
        72, 6, 3, False, "beep", 0.5, "2", False)
    # sin --save, nada se guarda; con él, sí
    app.main(["cli", "--bpm", "66", "--wav", "/dev/null", "--bars", "1"])
    assert settings.load() == Settings()
    app.main(["cli", "--bpm", "66", "--wav", "/dev/null", "--bars", "1", "--save"])
    assert settings.load().bpm == 66


def test_devices(monkeypatch, capsys):
    monkeypatch.setattr(engine, "output_devices", lambda: [(3, "Speakers", 48000)])
    assert app.main(["devices"]) == 0
    assert capsys.readouterr().out == "  3  Speakers  (48000 Hz)\n"
    monkeypatch.setattr(engine, "output_devices", list)
    assert app.main(["devices"]) == 1


def test_help_in_spanish(capsys):
    try:
        with pytest.raises(SystemExit):
            app.main(["--help", "--language", "es"])
    finally:
        interface.use("en")
    out = capsys.readouterr().out
    assert out.startswith("uso: py-metronome")
    assert "Un metrónomo" in out and "pulsos por compás" in out


def test_spanish_decimal_comma(tmp_path, capsys):
    try:
        app.main(["cli", "--wav", str(tmp_path / "x.wav"), "--bars", "1", "--language", "es"])
    finally:
        interface.use("en")
    assert "1 compás, 2,06 s" in capsys.readouterr().out


def test_module_runs():
    done = subprocess.run([sys.executable, "-m", "py_metronome", "--version"], capture_output=True, text=True,
                          check=False)
    assert done.returncode == 0 and done.stdout.startswith("py-metronome ")


def test_parse_keys():
    # las flechas en los dos modos de la terminal, Re Pág y Av Pág, y lo que no es una tecla nuestra
    assert cli.parse_keys(b"\x1b[C\x1bOD\x1b[A\x1bOBx\x1b[5~\x1b[6~+-q") == [
        "faster", "slower", "louder", "softer", "faster10", "slower10", "louder", "softer", "quit"]
    assert cli.parse_keys(b"") == []


class Typed:
    """Keys typed while it plays: each read() gives the next list."""

    def __init__(self, *reads):
        self.reads = list(reads)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def read(self):
        return self.reads.pop(0) if self.reads else []


def test_keys_change_tempo_and_volume():
    out = Tty()
    s = Settings(bpm=200, beats=2, volume=0.5)
    assert cli.run(s, bars=2, out=out, factory=FakeMetronome, keys=Typed(["faster", "louder"])) == 0
    text = out.getvalue()
    assert "↓↑ volume" in text.splitlines()[0]
    # la línea dice el tempo y el volumen nuevos; la configuración guardada no cambia
    assert "201 BPM   60 %" in text
    assert settings.load().bpm == 120


def test_q_stops():
    out = Tty()
    assert cli.run(Settings(bpm=60), out=out, factory=FakeMetronome, keys=Typed([], ["quit"])) == 0
    assert out.getvalue().endswith("\n")


def test_boost_options(capsys):
    args = app.parser().parse_args(["cli", "--boost", "--boost-factor", "2.5"])
    s = app.apply(args, Settings())
    assert (s.boost, s.boost_factor) == (True, 2.5)
    assert app.apply(app.parser().parse_args(["cli", "--no-boost"]), Settings(boost=True)).boost is False
    with pytest.raises(SystemExit):
        app.parser().parse_args(["cli", "--boost-factor", "1.7"])


def test_animation_option():
    """--animation is that of the interface opened: the terminal has its own."""
    s = app.apply(app.parser().parse_args(["tui", "--animation", "ball"]), Settings())
    assert (s.animation, s.terminal_animation) == ("pendulum", "ball")
    s = app.apply(app.parser().parse_args(["--animation", "sweep"]), Settings())
    assert (s.animation, s.terminal_animation) == ("sweep", "sweep")


def test_v_toggles_boost():
    assert cli.parse_keys(b"v") == ["boost"]
    out = Tty()
    s = Settings(bpm=200, beats=2, volume=0.8)
    assert cli.run(s, bars=2, out=out, factory=FakeMetronome, keys=Typed(["boost"])) == 0
    # el volumen con su refuerzo, en la línea
    assert "200 BPM   80 % ×1.8" in out.getvalue()


def test_dots_can_be_hidden():
    """Without the marks of the beats, the line has the bar, the tempo and the volume; d shows or hides them."""
    s = Settings(beats=4, show_beats=False)
    assert cli.line(Tick(0, 2, 1, 0), s) == "bar    3   120 BPM   80 %"
    assert cli.parse_keys(b"dD") == ["show_beats", "show_beats"]
    args = app.parser().parse_args(["cli", "--no-dots"])
    assert app.apply(args, Settings()).show_beats is False
    out = Tty()
    assert cli.run(Settings(bpm=200, beats=2), bars=2, out=out, factory=FakeMetronome, keys=Typed(["show_beats"])) == 0
    assert "bar    1   ● ○" not in out.getvalue().split("\r")[-1]


def test_windows_keys():
    """The Windows console gives a special key as a prefix and its code; the rest as on other terminals."""
    assert cli.parse_windows_keys(["\xe0", "M", "\x00", "K", "\xe0", "H", "\xe0", "P", "\xe0", "I", "\xe0", "Q",
                                   "v", "d", "q", "x", "\xe0", "Z"]) == [
        "faster", "slower", "louder", "softer", "faster10", "slower10", "boost", "show_beats", "quit"]


def test_cli_imports_nothing_unix_only():
    """termios, tty and select are imported only where they are used, so that the command line runs on Windows."""
    import ast

    tree = ast.parse(Path(cli.__file__).read_text(encoding="utf-8"))
    top = {alias.name for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))
           for alias in node.names}
    assert not top & {"termios", "tty", "select", "msvcrt"}
