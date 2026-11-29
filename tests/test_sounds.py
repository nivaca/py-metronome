"""Los sonidos: su largo, su nivel, y que el acento, el pulso y la subdivisión se distingan."""

from __future__ import annotations

import numpy as np
import pytest

from py_metronome import sounds


@pytest.mark.parametrize("sound", sounds.SOUNDS)
@pytest.mark.parametrize("rate", [44100, 48000])
def test_shape_and_level(sound, rate):
    bank = sounds.bank(sound, rate)
    assert set(bank) == set(sounds.KINDS)
    for kind, x in bank.items():
        assert x.dtype == np.float32
        assert len(x) == int(sounds.LENGTH * rate)
        assert np.max(np.abs(x)) == pytest.approx(sounds.LEVEL[kind], rel=1e-5)
        # empieza en silencio (sin chasquido) y acaba casi apagado
        assert abs(x[0]) < 1e-3
        assert np.max(np.abs(x[-50:])) < 0.05 * sounds.LEVEL[kind]


@pytest.mark.parametrize("sound", sounds.SOUNDS)
def test_kinds_differ(sound):
    bank = sounds.bank(sound, 48000)
    assert not np.allclose(bank["accent"] / sounds.LEVEL["accent"], bank["beat"] / sounds.LEVEL["beat"])
    assert not np.allclose(bank["beat"] / sounds.LEVEL["beat"], bank["sub"] / sounds.LEVEL["sub"])


def test_unknown_sound_is_wood():
    a, b = sounds.bank("bell", 48000), sounds.bank("wood", 48000)
    assert all(np.array_equal(a[k], b[k]) for k in sounds.KINDS)


def test_wood_pitch():
    x = sounds.make("wood", "beat", 48000).astype(np.float64)
    spectrum = np.abs(np.fft.rfft(x, 1 << 16))
    peak = np.argmax(spectrum) * 48000 / (1 << 16)
    assert peak == pytest.approx(sounds.PITCH["beat"], abs=5)


def test_woodblock_modes():
    """La caja china suena en su modo más grave, y sus modos no son armónicos: nada en la octava."""
    x = sounds.make("woodblock", "beat", 48000).astype(np.float64)
    spectrum = np.abs(np.fft.rfft(x, 1 << 16))
    hz = np.fft.rfftfreq(1 << 16, 1 / 48000)
    base = sounds.WOODBLOCK_PITCH["beat"]
    assert hz[np.argmax(spectrum)] == pytest.approx(base, abs=10)

    def near(f):
        return spectrum[np.abs(hz - f) < 30].max()

    # el segundo modo se oye, la octava (que haría una nota) mucho menos
    assert near(base * sounds.WOODBLOCK_MODES[1][0]) > 0.2 * near(base)
    assert near(2 * base) < 0.1 * near(base)


def _spectrum(sound, kind="beat"):
    x = sounds.make(sound, kind, 48000).astype(np.float64)
    return np.fft.rfftfreq(1 << 16, 1 / 48000), np.abs(np.fft.rfft(x, 1 << 16))


def test_cowbell_has_its_two_tones():
    hz, spectrum = _spectrum("cowbell")
    peaks = sorted(hz[np.argsort(spectrum)[-200:]])
    for f in sounds.COWBELL:
        assert any(abs(p - f) < 15 for p in peaks), f


def test_claves_pitch():
    hz, spectrum = _spectrum("claves")
    assert hz[np.argmax(spectrum)] == pytest.approx(sounds.CLAVES, abs=15)


def test_hihat_is_bright():
    """Most of the hi-hat's energy is above 3 kHz."""
    hz, spectrum = _spectrum("hihat")
    energy = spectrum ** 2
    assert energy[hz > 3000].sum() > 0.8 * energy.sum()
