"""El motor: los golpes, puestos en la muestra exacta, y la salida de sonido.

Clicker hace la pista de golpes bloque a bloque, sin saber nada de la
tarjeta de sonido: lleva la posición del próximo golpe en muestras, con
decimales, de modo que a ningún tempo se acumula un error de redondeo, y
mezcla cada sonido donde cae, aunque empiece en un bloque y acabe en otro.
Metronome lo conecta con la salida (sounddevice) y dice qué golpe se está
oyendo ahora, teniendo en cuenta el retardo de la tarjeta, para que las
interfaces lo muestren a tiempo.

El soplo para los auriculares Bluetooth viene de py-slowdown: muchos se
silencian mientras reciben silencio y tardan en despertar, y se tragaban los
golpes cortos y aislados.
"""

from __future__ import annotations

import threading
import time
import wave
from collections import deque
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from . import sounds
from .settings import Settings

RATE = 48000
# Seconds of the sound card's buffer: room for when Python is slow to serve it (as in py-slowdown)
OUTPUT_LATENCY = 0.1
# El primer golpe suena tras este silencio (segundos): la salida ya está despierta
LEAD = 0.25
# El soplo del principio y el de entre golpes (como en py-slowdown)
WAKE_LEVEL = 0.002
KEEP_LEVEL = 0.0008


@dataclass(frozen=True)
class Tick:
    """One click: the frame where it starts, its bar (from 0), its beat in the bar (from 0) and its subdivision
    in the beat (0: the beat itself)."""

    frame: int
    bar: int
    beat: int
    sub: int

    @property
    def kind(self) -> str:
        return "sub" if self.sub else "beat"


class Clicker:
    """Makes the click track of SETTINGS at RATE, block by block."""

    def __init__(self, settings: Settings, rate: int = RATE, lead: float = LEAD,
                 keep_awake: bool | None = None) -> None:
        self.rate = rate
        self.settings = settings
        self.keep_awake = settings.keep_awake if keep_awake is None else keep_awake
        self.frame = 0  # el próximo cuadro que se hará
        self.lead = int(lead * rate)
        self._next = float(self.lead)  # where the next click falls, in frames (with decimals)
        self._last = 0.0  # where the last one fell
        self._bar = self._beat = self._sub = 0
        self._voices: list[tuple[np.ndarray, int]] = []  # (muestras, cuadro donde empiezan)
        self._bank = sounds.bank(settings.sound, rate)
        self.ticks: deque[Tick] = deque(maxlen=256)
        self._rng = np.random.default_rng(7)
        # Bars to play before stopping (None: for ever), and the frame where the first one left out would fall
        self.limit: int | None = None
        self.end: int | None = None

    def period(self, settings: Settings | None = None) -> float:
        """Frames between two clicks (a subdivision, or a beat without them)."""
        s = settings or self.settings
        return self.rate * 60.0 / s.bpm / s.subdivision

    def configure(self, settings: Settings) -> None:
        """New settings, heard from the next click; with a new tempo, that click comes one new period after the
        last one."""
        old = self.settings
        if settings.sound != old.sound:
            self._bank = sounds.bank(settings.sound, self.rate)
        if self.ticks and (settings.bpm, settings.subdivision) != (old.bpm, old.subdivision):
            # el próximo golpe, a un período nuevo del último (o ya, si ese momento pasó)
            self._next = max(float(self.frame), self._last + self.period(settings))
        self.settings = settings
        self.keep_awake = settings.keep_awake

    def kind(self, beat: int, sub: int) -> str:
        """accent, beat or sub."""
        if sub:
            return "sub"
        return "accent" if beat == 0 and self.settings.accent else "beat"

    def render(self, n: int) -> np.ndarray:
        """The next N frames of the click track, mono float32."""
        s = self.settings
        start, end = self.frame, self.frame + n
        # The clicks that begin in this block
        while self._next < end:
            at = round(self._next)
            # (un compás o una subdivisión que se acortan pasan al siguiente pulso o compás)
            if self._sub >= s.subdivision:
                self._sub = 0
                self._beat += 1
            if self._beat >= s.beats:
                self._beat = 0
                self._bar += 1
            # con un límite de compases, el primero de más ya no suena
            if self.limit is not None and self._bar >= self.limit:
                self.end = at
                self._next = float("inf")
                break
            tick = Tick(at, self._bar, self._beat, self._sub)
            self.ticks.append(tick)
            # (con el refuerzo puede pasar de 1: lo que sobra se recorta al final del bloque)
            sample = self._bank[self.kind(tick.beat, tick.sub)] * np.float32(s.gain())
            self._voices.append((sample, at))
            self._last = self._next
            self._next += self.period()
            # el contador: la vuelta al pulso y al compás se hace antes del golpe siguiente
            self._sub += 1
        out = np.zeros(n, dtype=np.float32)
        # Mix every sound into the part of it that falls in this block
        alive = []
        for sample, at in self._voices:
            lo, hi = max(at, start), min(at + len(sample), end)
            if lo < hi:
                out[lo - start:hi - start] += sample[lo - at:hi - at]
            if at + len(sample) > end:
                alive.append((sample, at))
        self._voices = alive
        if self.keep_awake:
            level = np.full(n, KEEP_LEVEL, dtype=np.float32)
            # stronger before the first click, to wake the output up
            if start < self.lead:
                level[:min(n, self.lead - start)] = WAKE_LEVEL
            out += self._rng.uniform(-1.0, 1.0, n).astype(np.float32) * level
        self.frame = end
        return np.clip(out, -1.0, 1.0)

    def bars(self, count: int) -> np.ndarray:
        """COUNT whole bars from the start, and the sound of the last click (for a WAV file)."""
        s = self.settings
        self.limit = count
        length = round(self.lead + count * s.beats * s.subdivision * self.period()) + len(self._bank["accent"])
        return self.render(length - self.frame)


def write_wav(path: str | Path, samples: np.ndarray, rate: int) -> None:
    """SAMPLES (-1..1, mono) as a 16-bit PCM WAV file."""
    data = (np.clip(samples, -1.0, 1.0 - 1 / 32768) * 32768).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())


# La PortAudio que traen la AppImage y el paquete de Debian (tools/build-libs.py), si la hay
BUNDLED_PORTAUDIO = Path(__file__).resolve().parent / "lib" / "libportaudio.so.2"


def sounddevice():
    """The sounddevice module (imported only when sound is needed: the tests and --wav do without it), with the
    package's own PortAudio if it has one.

    sounddevice looks for PortAudio only by its name, with ctypes.util.find_library; while it is imported, it is
    pointed to the package's. (As in py-tuner and py-slowdown.)"""
    import sys

    if "sounddevice" in sys.modules:
        return sys.modules["sounddevice"]
    if not BUNDLED_PORTAUDIO.is_file():
        import sounddevice as module

        return module
    import ctypes.util

    original = ctypes.util.find_library
    ctypes.util.find_library = lambda name: str(BUNDLED_PORTAUDIO) if name == "portaudio" else original(name)
    try:
        import sounddevice as module
    finally:
        ctypes.util.find_library = original
    return module


def device_arg(device: str | None) -> int | str | None:
    """The device setting as sounddevice wants it: a number, part of a name, or None for the default."""
    if device is None or device == "":
        return None
    return int(device) if device.isdigit() else device


def output_devices() -> list[tuple[int, str, int]]:
    """[(index, name, default rate)] of the devices that can play sound; empty without PortAudio."""
    try:
        found = sounddevice().query_devices()
    except Exception:  # noqa: BLE001 (sin PortAudio, sounddevice levanta OSError u otros)
        return []
    return [(i, d["name"], int(d["default_samplerate"])) for i, d in enumerate(found)
            if d["max_output_channels"] > 0]


class Metronome:
    """The click track through the sound card, and which click is heard now."""

    def __init__(self, settings: Settings, rate: int | None = None, bars: int | None = None) -> None:
        self.settings = settings
        self.bars = bars
        self.rate = rate or RATE
        self._wanted_rate = rate
        self.clicker: Clicker | None = None
        self._stream = None
        self._lock = threading.Lock()
        # (instante del bloque, su primer cuadro, segundos hasta que suena)
        self._sync: tuple[float, int, float] | None = None
        self.latency = OUTPUT_LATENCY
        self.underflows = 0
        self.device_name = ""

    @property
    def running(self) -> bool:
        return self._stream is not None

    def start(self) -> None:
        """Starts the clicks from the first beat; raises sounddevice's error if there is no output."""
        if self.running:
            return
        sd = sounddevice()
        device = device_arg(self.settings.device)
        info = sd.query_devices(device, "output")
        self.device_name = info["name"]
        self.rate = self._wanted_rate or int(info["default_samplerate"])
        # mono if the card takes it; if not, the same click in both channels
        channels = max(1, min(2, int(info["max_output_channels"])))
        with self._lock:
            self.clicker = Clicker(self.settings, self.rate)
            self.clicker.limit = self.bars
            self._sync = None
        stream = sd.OutputStream(samplerate=self.rate, channels=channels, dtype="float32", device=device,
                                 callback=self._callback, latency=OUTPUT_LATENCY)
        stream.start()
        self.latency = float(stream.latency)
        self._stream = stream

    def stop(self) -> None:
        stream, self._stream = self._stream, None
        if stream is not None:
            stream.abort()
            stream.close()
        self._sync = None

    def _callback(self, outdata, frames, time_info, status) -> None:
        # In PortAudio's thread: as little as possible, and never an exception
        if status.output_underflow:
            self.underflows += 1
        with self._lock:
            block = self.clicker.render(frames)
            first = self.clicker.frame - frames
        outdata[:] = block[:, None]
        delay = time_info.outputBufferDacTime - time_info.currentTime
        # (algunos sistemas dan 0 o basura: entonces vale la latencia de la salida)
        if not 0.0 < delay < 2.0:
            delay = self.latency
        self._sync = (time.monotonic(), first, delay)

    def configure(self, settings: Settings) -> None:
        """New settings while it plays (the device is taken only at start())."""
        self.settings = replace(settings)
        with self._lock:
            if self.clicker is not None:
                self.clicker.configure(self.settings)

    def heard_frame(self, now: float | None = None) -> float | None:
        """The frame of the click track that the speaker plays at NOW (monotonic seconds), or None before the
        first block."""
        sync = self._sync
        if sync is None:
            return None
        when, first, delay = sync
        now = time.monotonic() if now is None else now
        return first + (now - when - delay) * self.rate

    def current(self, now: float | None = None) -> Tick | None:
        """The last click heard by NOW, or None before the first."""
        heard = self.heard_frame(now)
        if heard is None or self.clicker is None:
            return None
        with self._lock:
            ticks = list(self.clicker.ticks)
        for tick in reversed(ticks):
            if tick.frame <= heard:
                return tick
        return None

    def position(self, now: float | None = None) -> tuple[Tick | None, float]:
        """The last click heard by NOW and how far the beat has gone since its beat sounded, from 0 (just heard)
        to 1 (the next beat is due); (None, 0.0) before the first click. The pendulum and the glow of the beats
        follow it."""
        now = time.monotonic() if now is None else now
        tick = self.current(now)
        heard = self.heard_frame(now)
        if tick is None or heard is None:
            return None, 0.0
        # (el pulso de una subdivisión empezó unas subdivisiones antes)
        beat = self.rate * 60.0 / self.settings.bpm
        start = tick.frame - tick.sub * beat / max(1, self.settings.subdivision)
        return tick, min(1.0, max(0.0, (heard - start) / beat))

    def finished(self, now: float | None = None) -> bool:
        """Whether the bars asked for have been played and heard to the end."""
        clicker = self.clicker
        if clicker is None or clicker.end is None:
            return False
        heard = self.heard_frame(now)
        return heard is not None and heard >= clicker.end + int(sounds.LENGTH * self.rate)
