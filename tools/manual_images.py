#!/usr/bin/env python3
"""Hace las imágenes del README y de los manuales (docs/MANUAL_en.tex, docs/MANUAL_es.tex), en inglés y en español:

    uv run python tools/manual_images.py

Escribe docs/img/gui_IDIOMA.png (la del README) y docs/img/manual/NOMBRE_IDIOMA.png: la ventana mientras suena, en
4/4 con corcheas y en 3/4 con tresillos, sin acento y con refuerzo, y el diálogo de ajustes; y, con
tools/terminal_images.py, docs/img/tui_IDIOMA.png y docs/img/cli_IDIOMA.png. El pulso que se ve es fijo (no hace falta sonido), las ventanas se
dibujan fuera de la pantalla, y la configuración del usuario no se lee ni se escribe (XDG_CONFIG_HOME apunta a una
carpeta temporal). (Como en py-tuner.)
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "docs" / "img" / "manual"
# el tamaño con que se abre la ventana con el péndulo (window.run)
SIZE = (460, 720)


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
        win.resize(*SIZE)
        # (sin su reloj: sin sonido detrás, borraría el pulso que se pone aquí)
        win.timer.stop()
        win.show()
        win.beat_view.show_tick(tick, glow)
        # (el péndulo: un pulso antes, para que el brazo vaya hacia el lado del pulso que suena)
        if tick.beat:
            win.pendulum.show_position(Tick(0, tick.bar, tick.beat - 1, 0), 0.0)
        win.pendulum.show_position(tick, 1.0 - glow)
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
        # Un vals lento, con tresillos y sin acento, en la caja china y con refuerzo (el volumen, en rojo): el
        # primer pulso, recién golpeado
        waltz = Settings(bpm=72, beats=3, subdivision=3, accent=False, sound="woodblock", volume=0.6, boost=True,
                         language=lang)
        shot(OUT / f"waltz_{lang}.png", waltz, Tick(0, 4, 0, 0), 0.95)
        dlg = window.SettingsDialog(common)
        dlg.show()
        save(dlg, OUT / f"settings_{lang}.png")
    interface.use("en")
    # la terminal y la línea de órdenes (tools/terminal_images.py, que necesita pyte, de las dependencias de desarrollo)
    import terminal_images

    terminal_images.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
