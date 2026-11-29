"""Los sonidos del metrónomo: el golpe del acento, el del pulso y el de la subdivisión.

Cada sonido es un arreglo corto de muestras float32, hecho una vez y
mezclado después donde cae cada golpe. El de madera es el de la cuenta
previa de py-slowdown (engine.count_in): una nota y su octava que se apagan
en pocos milisegundos. El de caja china imita el bloque de madera hueco
que se golpea con una baqueta: tres modos de vibración inarmónicos, que se
apagan antes cuanto más agudos, sobre el ruido breve del golpe. El cencerro
es el de las cajas de ritmos: dos ondas cuadradas desafinadas entre sí. Las
claves, un tono agudo casi puro que se apaga enseguida; el hi-hat, ruido muy
brillante con un brillo metálico. Los otros dos son un pitido (un seno puro)
y un clic (ruido filtrado, muy breve).
"""

from __future__ import annotations

import numpy as np

SOUNDS = ("wood", "woodblock", "cowbell", "claves", "hihat", "beep", "click")
KINDS = ("accent", "beat", "sub")

# Length of every sound, in seconds
LENGTH = 0.06
# La subida del principio (segundos), para que el golpe no chasquee
RISE = 0.002

# La altura de cada golpe: el acento más agudo, la subdivisión más grave
PITCH = {"accent": 1760.0, "beat": 1320.0, "sub": 990.0}
# Loudness of each kind, before the volume
LEVEL = {"accent": 1.0, "beat": 0.7, "sub": 0.4}

# The woodblock: the lowest mode of each kind, lower than the wood's note (a real block sounds there)
WOODBLOCK_PITCH = {"accent": 1050.0, "beat": 800.0, "sub": 620.0}
# Sus modos: la razón con el más grave, la amplitud y el tiempo de caída (segundos)
WOODBLOCK_MODES = ((1.0, 1.0, 0.018), (2.43, 0.5, 0.009), (3.87, 0.25, 0.005))

# The cowbell of drum machines: two square waves a little less than a fifth apart (those of the beat; the accent
# a fourth higher, the subdivision a fourth lower)
COWBELL = (540.0, 800.0)
# Claves: a nearly pure tone, high and short
CLAVES = 2500.0
# Hi-hat: the metallic tones under its noise (square waves at unrelated frequencies, as drum machines do)
HIHAT_TONES = (3205.0, 4304.0, 5369.6, 6522.7)


def _envelope(n: int, rate: int, decay: float) -> np.ndarray:
    """An exponential decay of DECAY seconds, with a short rise at the start."""
    t = np.arange(n) / rate
    env = np.exp(-t / decay)
    rise = max(1, int(RISE * rate))
    env[:rise] *= np.linspace(0.0, 1.0, rise)
    return env


def make(sound: str, kind: str, rate: int) -> np.ndarray:
    """The samples of SOUND (one of SOUNDS) for KIND (accent, beat or sub) at RATE, peak at its LEVEL."""
    n = int(LENGTH * rate)
    t = np.arange(n) / rate
    pitch = PITCH[kind]
    if sound == "beep":
        # a sine with a slow decay and a soft end
        x = np.sin(2 * np.pi * pitch * 0.6 * t) * _envelope(n, rate, 0.04)
        fade = max(1, int(0.01 * rate))
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    elif sound == "cowbell":
        # Dos cuadradas de banda limitada (los armónicos impares hasta el quinto), un golpe seco y una cola corta
        ratio = pitch / PITCH["beat"]
        x = np.zeros(n)
        for f in COWBELL:
            for h in (1, 3, 5):
                x += np.sin(2 * np.pi * f * ratio * h * t) / h
        x *= 0.6 * _envelope(n, rate, 0.008) + 0.4 * _envelope(n, rate, 0.04)
        fade = max(1, int(0.01 * rate))
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    elif sound == "claves":
        # (un tono y un poco de su modo de arriba, que se apaga antes)
        f = CLAVES * pitch / PITCH["beat"]
        x = np.sin(2 * np.pi * f * t) * _envelope(n, rate, 0.012)
        x += 0.15 * np.sin(2 * np.pi * f * 2.76 * t) * _envelope(n, rate, 0.004)
    elif sound == "hihat":
        # Ruido muy brillante (dos diferencias: le quitan los graves) y los tonos metálicos debajo
        rng = np.random.default_rng(20 + KINDS.index(kind))
        noise = np.diff(rng.uniform(-1.0, 1.0, n + 2), n=2) / 4
        metal = sum(np.sign(np.sin(2 * np.pi * f * t)) for f in HIHAT_TONES) / len(HIHAT_TONES)
        # el acento suena más largo, la subdivisión más corta
        decay = {"accent": 0.03, "beat": 0.018, "sub": 0.01}[kind]
        x = (noise + 0.3 * metal) * _envelope(n, rate, decay)
        fade = max(1, int(0.01 * rate))
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    elif sound == "click":
        # White noise through a first difference (brighter), very short
        rng = np.random.default_rng(KINDS.index(kind))
        noise = np.diff(rng.uniform(-1.0, 1.0, n + 1))
        x = noise * _envelope(n, rate, 0.003 if kind != "accent" else 0.005)
        # el acento lleva además un poco de tono, para distinguirlo
        if kind == "accent":
            x += 0.5 * np.sin(2 * np.pi * pitch * t) * _envelope(n, rate, 0.01)
    elif sound == "woodblock":
        # Modos inarmónicos: no hay octava, por eso suena a madera hueca y no a nota
        base = WOODBLOCK_PITCH[kind]
        x = np.zeros(n)
        for ratio, amplitude, decay in WOODBLOCK_MODES:
            x += amplitude * np.sin(2 * np.pi * base * ratio * t) * _envelope(n, rate, decay)
        # el golpe de la baqueta: ruido brillante de un par de milisegundos
        rng = np.random.default_rng(10 + KINDS.index(kind))
        x += 0.3 * np.diff(rng.uniform(-1.0, 1.0, n + 1)) * _envelope(n, rate, 0.0015)
        # (sin chasquido al final, aunque el último modo no se haya apagado del todo)
        fade = max(1, int(0.01 * rate))
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    else:
        # madera: la nota y su octava, que se apagan pronto
        x = (np.sin(2 * np.pi * pitch * t) + 0.35 * np.sin(2 * np.pi * 2 * pitch * t)) * _envelope(n, rate, 0.015)
    peak = float(np.max(np.abs(x)))
    if peak > 0:
        x = x / peak * LEVEL[kind]
    return x.astype(np.float32)


def bank(sound: str, rate: int) -> dict[str, np.ndarray]:
    """{kind: samples} of SOUND at RATE, for the three kinds."""
    if sound not in SOUNDS:
        sound = SOUNDS[0]
    return {kind: make(sound, kind, rate) for kind in KINDS}
