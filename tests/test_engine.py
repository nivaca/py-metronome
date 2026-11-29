"""El motor: cada golpe en su muestra exacta, sin deriva, sea cual sea el tamaño de los bloques, y la salida."""

from __future__ import annotations

import time
import wave
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from py_metronome import engine, sounds
from py_metronome.engine import Clicker, Metronome, Tick
from py_metronome.settings import Settings

RATE = 48000


def quiet(**values) -> Settings:
    """Settings without the keep-awake noise, so that the track is the clicks alone."""
    return replace(Settings(keep_awake=False), **values)


def run_for(clicker: Clicker, seconds: float, block: int = 512) -> np.ndarray:
    parts = []
    while clicker.frame < seconds * clicker.rate:
        parts.append(clicker.render(block))
    return np.concatenate(parts)


@pytest.mark.parametrize("bpm,rate", [(120, 48000), (113, 44100), (37, 44100), (299, 48000)])
def test_no_drift(bpm, rate):
    """After many beats, each click is still at the frame of lead + n·period, rounded: no error piles up."""
    c = Clicker(quiet(bpm=bpm), rate)
    seconds = 2000 * 60 / bpm
    c.ticks = __import__("collections").deque(maxlen=None)
    while c.frame < seconds * rate:
        c.render(4096)
    period = rate * 60 / bpm
    frames = [t.frame for t in c.ticks]
    expected = [round(c.lead + n * period) for n in range(len(frames))]
    assert len(frames) >= 1999
    assert frames == expected


def test_blocks_do_not_matter():
    """The same track whatever the size of the blocks, also with clicks that cross from one into the next."""
    s = quiet(bpm=187, subdivision=3)
    one = Clicker(s, RATE).render(RATE * 3)
    rng = np.random.default_rng(1)
    c = Clicker(s, RATE)
    parts = []
    while c.frame < RATE * 3:
        parts.append(c.render(int(min(rng.integers(1, 900), RATE * 3 - c.frame))))
    assert np.array_equal(np.concatenate(parts), one)


def test_click_lands_where_it_should():
    c = Clicker(quiet(bpm=60, accent=True), RATE)
    x = c.render(int(2.5 * RATE))
    accent = sounds.bank("wood", RATE)["accent"] * np.float32(0.8)
    beat = sounds.bank("wood", RATE)["beat"] * np.float32(0.8)
    at = c.lead
    assert np.allclose(x[at:at + len(accent)], accent)
    assert np.all(x[:at] == 0)
    at += RATE
    assert np.allclose(x[at:at + len(beat)], beat)
    # entre los golpes, silencio
    assert np.all(x[c.lead + len(accent):c.lead + RATE] == 0)


def test_counting_and_kinds():
    c = Clicker(quiet(bpm=240, beats=3, subdivision=2), RATE)
    run_for(c, 4.0)
    ticks = list(c.ticks)
    assert [(t.bar, t.beat, t.sub) for t in ticks[:7]] == [
        (0, 0, 0), (0, 0, 1), (0, 1, 0), (0, 1, 1), (0, 2, 0), (0, 2, 1), (1, 0, 0)]
    assert c.kind(0, 0) == "accent" and c.kind(1, 0) == "beat" and c.kind(0, 1) == "sub"
    c.configure(replace(c.settings, accent=False))
    assert c.kind(0, 0) == "beat"
    # dos golpes por pulso: medio período
    assert ticks[1].frame - ticks[0].frame == round(RATE * 60 / 240 / 2)


def test_tempo_change_counts_from_the_last_click():
    c = Clicker(quiet(bpm=60), RATE)
    c.render(c.lead + 1)  # suena el primer golpe
    first = c.ticks[-1].frame
    c.configure(replace(c.settings, bpm=120))
    run_for(c, 3.0)
    frames = [t.frame for t in c.ticks]
    assert frames[1] - first == RATE // 2
    assert frames[2] - frames[1] == RATE // 2


def test_tempo_change_when_the_new_beat_is_already_past():
    c = Clicker(quiet(bpm=30), RATE)
    c.render(c.lead + int(1.5 * RATE))  # 1,5 s tras el primer golpe
    now = c.frame
    c.configure(replace(c.settings, bpm=120))  # el próximo debía sonar 0,5 s tras el primero
    c.render(1024)
    assert c.ticks[-1].frame == now


def test_fewer_beats_wrap_at_once():
    c = Clicker(quiet(bpm=300, beats=8), RATE)
    while len(c.ticks) < 6:
        c.render(256)
    c.configure(replace(c.settings, beats=3))
    while len(c.ticks) < 8:
        c.render(256)
    assert [t.beat for t in c.ticks][5:8] == [5, 0, 1]
    assert c.ticks[6].bar == 1


def test_limit_and_bars():
    c = Clicker(quiet(bpm=120, beats=4), RATE, lead=0.0, keep_awake=False)
    x = c.bars(2)
    assert len(c.ticks) == 8
    assert c.end == round(8 * RATE / 2)
    assert len(x) == c.end + int(sounds.LENGTH * RATE)
    assert c.ticks[0].frame == 0


def test_sound_and_volume_changes():
    c = Clicker(quiet(bpm=60, volume=0.0), RATE)
    assert np.all(c.render(2 * RATE) == 0)
    c.configure(replace(c.settings, volume=1.0, sound="beep"))
    x = c.render(RATE)
    assert np.max(np.abs(x)) == pytest.approx(sounds.LEVEL["beat"], rel=1e-5)


def test_keep_awake_noise():
    c = Clicker(Settings(bpm=20), RATE)
    x = c.render(c.lead)
    assert 0 < np.max(np.abs(x)) <= engine.WAKE_LEVEL
    y = c.render(RATE * 2)
    gap = y[int(sounds.LENGTH * RATE):]
    assert 0 < np.max(np.abs(gap)) <= engine.KEEP_LEVEL
    c.configure(replace(c.settings, keep_awake=False))
    assert np.all(c.render(RATE) == 0)


def test_write_wav(tmp_path):
    x = np.array([0.0, 0.5, -0.5, 1.0, -1.0], dtype=np.float32)
    path = tmp_path / "x.wav"
    engine.write_wav(path, x, 44100)
    with wave.open(str(path)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()) == (1, 2, 44100, 5)
        data = np.frombuffer(w.readframes(5), "<i2")
    assert list(data) == [0, 16384, -16384, 32767, -32768]


def test_device_arg():
    assert engine.device_arg(None) is None and engine.device_arg("") is None
    assert engine.device_arg("3") == 3
    assert engine.device_arg("USB") == "USB"


def test_callback_and_what_is_heard():
    """The callback fills the block, and the click heard is the one the delay of the card brings to now."""
    m = Metronome(quiet(bpm=120), rate=RATE)
    m.clicker = Clicker(m.settings, RATE)
    out = np.zeros((RATE, 2), dtype=np.float32)
    info = SimpleNamespace(outputBufferDacTime=10.2, currentTime=10.0)
    status = SimpleNamespace(output_underflow=False)
    m._callback(out, RATE, info, status)
    assert np.array_equal(out[:, 0], out[:, 1]) and np.any(out != 0)
    when, first, delay = m._sync
    assert first == 0 and delay == pytest.approx(0.2)
    # 0,2 s de retardo: a 0,3 s del bloque suena el cuadro de 0,1 s, antes del primer golpe (0,25 s)
    assert m.current(when + 0.3) is None
    assert m.current(when + 0.5) == Tick(m.clicker.lead, 0, 0, 0)
    assert m.current(when + 0.2 + 0.25 + 0.51).beat == 1
    # A nonsense delay falls back to the latency of the output
    m._callback(out, RATE, SimpleNamespace(outputBufferDacTime=0.0, currentTime=55.0), status)
    assert m._sync[2] == m.latency
    m._callback(out, RATE, info, SimpleNamespace(output_underflow=True))
    assert m.underflows == 1


def test_finished():
    m = Metronome(quiet(bpm=300, beats=1), rate=RATE, bars=2)
    m.clicker = Clicker(m.settings, RATE)
    m.clicker.limit = 2
    status = SimpleNamespace(output_underflow=False)
    out = np.zeros((RATE, 1), dtype=np.float32)
    m._callback(out, RATE, SimpleNamespace(outputBufferDacTime=1.0, currentTime=1.0), status)
    assert m.clicker.end == m.clicker.lead + 2 * RATE // 5
    when, _, delay = m._sync
    assert not m.finished(when + delay + m.clicker.end / RATE)
    assert m.finished(when + delay + m.clicker.end / RATE + sounds.LENGTH + 0.001)


def test_configure_before_start():
    m = Metronome(quiet())
    m.configure(replace(m.settings, bpm=90))
    assert m.settings.bpm == 90 and m.current() is None and not m.running


def test_real_output_if_there_is_one():
    """One bar through the sound card itself, silent, when the machine has one (skipped otherwise)."""
    if not engine.output_devices():
        pytest.skip("no output device")
    m = Metronome(quiet(bpm=300, volume=0.0), bars=1)  # (sin que se oiga)
    try:
        m.start()
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"the output does not open: {exc}")
    try:
        deadline = time.monotonic() + 5
        while not m.finished() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert m.finished()
        assert [t.beat for t in m.clicker.ticks] == [0, 1, 2, 3]
    finally:
        m.stop()
    assert not m.running


def test_boost_louder_and_cut_off():
    """With the boost, the clicks are louder by its factor, and what passes full scale is cut off."""
    quiet = Clicker(Settings(volume=0.5, keep_awake=False), RATE, lead=0.0).bars(1)
    boosted = Clicker(Settings(volume=0.5, boost=True, boost_factor=1.5, keep_awake=False), RATE, lead=0.0).bars(1)
    assert np.max(np.abs(boosted)) == pytest.approx(1.5 * np.max(np.abs(quiet)), rel=1e-4)
    loud = Clicker(Settings(volume=1.0, boost=True, boost_factor=3.0, keep_awake=False), RATE, lead=0.0).bars(1)
    assert np.max(np.abs(loud)) == pytest.approx(1.0)


def test_position_through_the_beat():
    """position(): the click heard and how far its beat has gone, also from a subdivision."""
    m = Metronome(Settings(bpm=60, subdivision=2), rate=RATE)
    m.clicker = Clicker(m.settings, RATE, lead=0.0)
    m.clicker.render(RATE * 2)
    m._sync = (100.0, 0, 0.0)  # el cuadro 0 suena en el instante 100
    tick, phase = m.position(100.25)
    assert (tick.beat, tick.sub) == (0, 0) and phase == pytest.approx(0.25)
    tick, phase = m.position(100.75)
    assert (tick.beat, tick.sub) == (0, 1) and phase == pytest.approx(0.75)
    tick, phase = m.position(101.1)
    assert tick.beat == 1 and phase == pytest.approx(0.1)
    assert Metronome(Settings()).position() == (None, 0.0)
