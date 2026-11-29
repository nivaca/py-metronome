"""Comprueba, con el Python de un instalador, que el programa corre por sí solo: encuentra el PortAudio que trae
sounddevice, escribe un compás de golpes en un WAV con la orden cli, abre la terminal (curses) y hace la ventana,
todo sin tarjeta de sonido. La corren tools/bundle-installer.py, antes de hacer el instalador, y
.github/workflows/installers.yml, una vez instalado.

    PYTHON check.py
"""

import os
import sys
import tempfile
import wave

# La configuración, en una carpeta de prueba (nunca la del usuario), y la ventana fuera de la pantalla
config = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = config.name
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy
import PySide6

from py_metronome import __version__, app, engine

# PortAudio: on Windows and macOS, the one in sounddevice's wheel, not one of the system. (On Linux it is the
# system's, and starting it may need a sound server that a machine of GitHub lacks: it isn't loaded here.)
if sys.platform in ("win32", "darwin"):
    sounddevice = engine.sounddevice()
    assert "_sounddevice_data" in sounddevice._libname, f"PortAudio from outside the package: {sounddevice._libname}"

# Un compás en un WAV, como py-metronome cli --wav (sin sonido)
with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, "bar.wav")
    code = app.main(["cli", "--wav", path, "--bars", "1", "--bpm", "120"])
    assert code == 0, code
    with wave.open(path, "rb") as f:
        seconds = f.getnframes() / f.getframerate()
    assert 1.9 < seconds < 2.5, seconds  # (cuatro tiempos a 120: dos segundos, y la cola del último)

from PySide6.QtWidgets import QApplication

# The terminal mode needs curses, which Windows's Python lacks unless a package gives it
from py_metronome import tui  # noqa: F401
from py_metronome.gui.window import Window
from py_metronome.settings import Settings

qt = QApplication([])
# (sin guardar nada, y sin arrancar el metrónomo: no hay tarjeta)
window = Window(Settings(), save=False)
window.show()
qt.processEvents()
window.close()
# (deleted with Qt still whole, as window.run() does: otherwise Python may crash as it ends)
import shiboken6

shiboken6.delete(window)
# (PortAudio solo donde se cargó: véase arriba)
portaudio = sounddevice.get_portaudio_version()[1] if sys.platform in ("win32", "darwin") else "the system's PortAudio"
print(f"py-metronome {__version__}: NumPy {numpy.__version__}, PySide6 {PySide6.__version__}, "
      f"{portaudio}; Python {sys.version.split()[0]}: "
      f"a bar written to a WAV file, the terminal module loaded, the window made")
config.cleanup()
