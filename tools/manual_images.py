#!/usr/bin/env python3
"""Hace las imágenes del README y de los manuales (docs/MANUAL_en.tex, docs/MANUAL_es.tex), en inglés y en español:

    uv run python tools/manual_images.py

Escribe docs/img/gui_IDIOMA.png (la del README) y docs/img/manual/NOMBRE_IDIOMA.png: la ventana mientras suena, en
4/4 con corcheas (con el péndulo y con el barrido) y en 3/4 con tresillos, sin acento, con refuerzo y con la
pelota, el progreso del compás, el gesto del director, y el diálogo de ajustes; y, con
tools/terminal_images.py, docs/img/tui_IDIOMA.png y docs/img/cli_IDIOMA.png. El pulso que se ve es fijo (no hace falta sonido), las ventanas se
dibujan fuera de la pantalla, y la configuración del usuario no se lee ni se escribe (XDG_CONFIG_HOME apunta a una
carpeta temporal). (Como en py-tuner.)
"""

from __future__ import annotations

import os
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "docs" / "img" / "manual"
# el ancho con que se abre la ventana (window.run; la altura depende de la animación)
SIZE = (460,)


def main() -> int:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="py-metronome-images-")
    import shiboken6
    from PySide6.QtCore import qInstallMessageHandler
    from PySide6.QtWidgets import QApplication

    # La plataforma "offscreen" avisa con cada ventana que no sabe de tamaños sugeridos: no importa aquí.
    def quiet(kind, context, message):
        if "propagateSizeHints" not in message:
            print(message, file=sys.stderr)

    qInstallMessageHandler(quiet)

    from py_metronome import interface
    from py_metronome.engine import Tick
    from py_metronome.gui import window
    from py_metronome.interface import tr
    from py_metronome.settings import Settings

    app = QApplication.instance() or QApplication([])
    OUT.mkdir(parents=True, exist_ok=True)

    def save(widget, path: Path) -> None:
        app.processEvents()
        widget.grab().save(str(path))
        print(f"Wrote {path.relative_to(ROOT)}")
        widget.close()
        shiboken6.delete(widget)

    def shot(path: Path, s: Settings, tick: Tick, glow: float) -> None:
        """The window as it looks while it plays, with TICK heard and its circle at GLOW."""
        win = window.Window(s, save=False)
        win.resize(SIZE[0], window.WINDOW_HEIGHTS.get(s.animation, 560))
        # (sin su reloj: sin sonido detrás, borraría el pulso que se pone aquí)
        win.timer.stop()
        win.show()
        win.beat_view.show_tick(tick, glow)
        # (el péndulo: un pulso antes, para que el brazo vaya hacia el lado del pulso que suena)
        if tick.beat:
            win.pendulum.show_position(Tick(0, tick.bar, tick.beat - 1, 0), 0.0)
            win.sweep.show_position(Tick(0, tick.bar, tick.beat - 1, 0), 0.0)
        win.pendulum.show_position(tick, 1.0 - glow)
        win.sweep.show_position(tick, 1.0 - glow)
        win.panel.show_position(tick, 1.0 - glow)
        win.bar_label.setText(tr("bar {number}", number=tick.bar + 1))
        win.play_button.setText(tr("Stop"))
        win.status.setText("pipewire · 48000 Hz")
        save(win, path)

    for lang in ("en", "es"):
        interface.use(lang)
        window.translate_qt(app)
        # 4/4 a 96 BPM con corcheas: suena la segunda corchea del segundo pulso
        common = Settings(bpm=96, beats=4, subdivision=2, language=lang)
        shot(ROOT / "docs" / "img" / f"gui_{lang}.png", common, Tick(0, 11, 1, 1), 0.55)
        shot(OUT / f"window_{lang}.png", common, Tick(0, 11, 1, 1), 0.55)
        # Un vals lento, con tresillos y sin acento, en la caja china y con refuerzo (el volumen, en rojo), y la
        # pelota a media altura, del primer pulso al segundo
        waltz = Settings(bpm=72, beats=3, subdivision=3, accent=False, sound="woodblock", volume=0.6, boost=True,
                         animation="ball", language=lang)
        shot(OUT / f"waltz_{lang}.png", waltz, Tick(0, 4, 0, 1), 0.6)
        # el barrido, a 4/4: el marcador va del segundo pulso al tercero
        shot(OUT / f"sweep_{lang}.png", replace(common, animation="sweep"), Tick(0, 11, 1, 1), 0.3)
        # El progreso del compás, a media altura del tercer pulso, y el gesto del director, del segundo al tercero
        shot(OUT / f"progress_{lang}.png", replace(common, animation="progress"), Tick(0, 11, 2, 1), 0.5)
        shot(OUT / f"conductor_{lang}.png", replace(common, animation="conductor"), Tick(0, 11, 1, 1), 0.45)
        dlg = window.SettingsDialog(common)
        dlg.show()
        save(dlg, OUT / f"settings_{lang}.png")
    interface.use("en")
    # la terminal y la línea de comandos (tools/terminal_images.py, que necesita pyte, de las dependencias de desarrollo)
    import terminal_images

    terminal_images.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
