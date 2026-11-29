"""Lo común de las pruebas: un metrónomo sin tarjeta de sonido y una carpeta de configuración propia para no tocar
la del usuario."""

from __future__ import annotations

import os
import time

import pytest

# Las ventanas de las pruebas se dibujan fuera de la pantalla, y la interfaz está en inglés, sea cual sea el
# idioma del sistema (también en los procesos que las pruebas lanzan).
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["LANGUAGE"] = "en"

from py_metronome.engine import Clicker, Metronome

# Frames the fake card renders ahead of what is heard (a tenth of a second)
AHEAD = 4800


class FakeMetronome(Metronome):
    """A Metronome whose sound card is the clock: what it would play is rendered as time passes, and the frame
    heard is the time since start() times the rate."""

    started = 0

    def start(self) -> None:
        self.clicker = Clicker(self.settings, self.rate)
        self.clicker.limit = self.bars
        self._stream = object()
        self._t0 = time.monotonic()
        self.device_name = "fake"
        FakeMetronome.started += 1

    def stop(self) -> None:
        self._stream = None

    def heard_frame(self, now: float | None = None) -> float | None:
        if self.clicker is None:
            return None
        now = time.monotonic() if now is None else now
        frame = (now - self._t0) * self.rate
        while self.clicker.frame < frame + AHEAD:
            self.clicker.render(1024)
        return frame


class BrokenMetronome(Metronome):
    """A Metronome without an output: start() fails as sounddevice does."""

    def start(self) -> None:
        raise OSError("no output device")


@pytest.fixture(autouse=True)
def config_home(tmp_path, monkeypatch):
    """Every test gets its own empty configuration folder."""
    home = tmp_path / "config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home))
    return home
