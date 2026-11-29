"""La línea de órdenes: las opciones, el archivo WAV y los pulsos que salen, línea a línea o en una sola."""

from __future__ import annotations

import io
import subprocess
import sys
import wave

import pytest
from conftest import BrokenMetronome, FakeMetronome

from py_metronome import app, cli, engine, interface, settings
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
