"""La ventana principal y el diálogo de ajustes.

Arriba, el tempo en grande con su nombre italiano, una barra y los botones
para cambiarlo; en el centro, los pulsos del compás como círculos, el que
suena encendido y apagándose a lo largo del pulso; debajo, Empezar y Marcar,
y el compás, la subdivisión, el acento, el sonido y el volumen. Todo cambio
se guarda en la configuración en el acto y se oye desde el golpe siguiente.
"""

from __future__ import annotations

import sys
import time
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .. import __version__, display, engine, interface, sounds, tempo
from .. import settings as settings_mod
from ..engine import Metronome, Tick
from ..interface import tr
from ..settings import Settings

ICON = Path(__file__).resolve().parent.parent / "icons" / "py-metronome.svg"
# La altura con que se abre la ventana, según la animación (sin ninguna, 560)
WINDOW_HEIGHTS = {"pendulum": 720, "ball": 650, "sweep": 610, "progress": 740, "flash": 720, "conductor": 760}

# Los colores de los pulsos: el acento, los demás, y uno apagado
ACCENT = QColor("#e8912d")
BEAT = QColor("#3a9ad9")
# Las teclas de la ventana entera, por su nombre en display.step(): ← → el tempo, ↑ ↓ el volumen, y Re Pág y
# Av Pág el tempo de diez en diez (las mismas que en la terminal)
STEPS = {Qt.Key.Key_Right: "faster", Qt.Key.Key_Left: "slower", Qt.Key.Key_Up: "louder", Qt.Key.Key_Down: "softer",
         Qt.Key.Key_PageUp: "faster10", Qt.Key.Key_PageDown: "slower10"}


# Las letras que son atajos de la ventana entera
LETTERS = (Qt.Key.Key_T, Qt.Key.Key_P, Qt.Key.Key_V, Qt.Key.Key_D)


class LettersPass(QObject):
    """Lets the letters of the window's shortcuts through a number box: Qt's boxes claim every printable key for
    their text before the shortcuts are looked at, though a number has no letters."""

    def eventFilter(self, obj, event) -> bool:
        if (event.type() == QEvent.Type.ShortcutOverride and event.key() in LETTERS
                and not event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier):
            # (sin aceptarlo: así el atajo de la ventana se lo lleva)
            event.ignore()
            return True
        return False


class BeatView(QWidget):
    """The beats of the bar as circles; the one heard lights up and fades through the beat. Under it, the
    subdivisions of the beat, as small dots. With the bouncing ball, the circles sit lower, and a ball hops from
    each one to the next, landing as its beat sounds."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.beats = 4
        self.subdivision = 1
        self.accent = True
        self.tick: Tick | None = None
        self.glow = 0.0  # 1 al sonar el golpe, 0 al llegar el siguiente
        self.ball = False
        self.marks = True  # los círculos y los puntos de las subdivisiones
        self.setMinimumHeight(110)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def set_bar(self, beats: int, subdivision: int, accent: bool) -> None:
        self.beats, self.subdivision, self.accent = beats, subdivision, accent
        self.update()

    def set_ball(self, on: bool) -> None:
        """The bouncing ball on or off; it needs room above the circles."""
        self.ball = on
        self.setMinimumHeight(200 if on else 110)
        self.update()

    def set_marks(self, on: bool) -> None:
        """The circles of the beats and the dots of the subdivisions, shown or not (the ball still hops)."""
        self.marks = on
        self.update()

    def show_tick(self, tick: Tick | None, glow: float) -> None:
        if tick != self.tick or abs(glow - self.glow) > 0.02:
            self.tick, self.glow = tick, glow
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        n = self.beats
        # el diámetro: que quepan todos, sin pasar de 56 píxeles
        cell = w / max(1, n)
        # (con la pelota, los círculos más abajo y algo menores: arriba va su vuelo)
        size = max(8.0, min(56.0, cell * 0.7, h * (0.3 if self.ball else 0.55)))
        y = h * (0.68 if self.ball else 0.4)
        muted = self.palette().color(self.foregroundRole())
        current = self.tick.beat if self.tick is not None else None
        for i in range(n):
            centre = QPointF(cell * (i + 0.5), y)
            if not self.marks:
                # Sin las marcas, la pelota cae en un trazo tenue donde iría la parte de arriba del círculo
                faint = QColor(muted)
                faint.setAlphaF(0.3)
                p.setPen(QPen(faint, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(centre.x() - 12, y - size / 2), QPointF(centre.x() + 12, y - size / 2))
                continue
            color = ACCENT if i == 0 and self.accent else BEAT
            p.setPen(QPen(color, 2))
            if i == current:
                # encendido, y apagándose a lo largo del pulso
                fill = QColor(color)
                fill.setAlphaF(0.25 + 0.75 * self.glow)
                p.setBrush(fill)
            else:
                p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(centre, size / 2, size / 2)
        # Subdivisions: small dots under the beats, the one heard filled
        if self.subdivision > 1 and self.marks:
            dot = max(4.0, size / 6)
            span = dot * 3 * self.subdivision
            x0 = (w - span) / 2 + dot * 1.5
            for k in range(self.subdivision):
                lit = current is not None and self.tick.sub == k
                p.setPen(QPen(muted, 1))
                p.setBrush(muted if lit else Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(x0 + k * dot * 3, h * (0.93 if self.ball else 0.85)), dot / 2, dot / 2)
        if self.ball:
            # La pelota: de un círculo al siguiente, a lo alto en medio del pulso y sobre el círculo al sonar
            where, height = display.hop(self.tick, n, 1.0 - self.glow)
            radius = max(5.0, size * 0.2)
            floor = y - size / 2 - radius - 2
            # (tan alto como lejos salta, hasta donde quepa: un salto corto es bajo)
            peak = max(radius, floor - min(cell * 0.55, (y - size / 2) * 0.85))
            centre = QPointF(cell * (where + 0.5), floor - (floor - peak) * height)
            heard = self.tick.beat if self.tick is not None else 0
            color = ACCENT if heard == 0 and self.accent and self.tick is not None else BEAT
            p.setPen(QPen(color.darker(130), 1.5))
            p.setBrush(color)
            p.drawEllipse(centre, radius, radius)
        p.end()


class SweepView(QWidget):
    """A marker that slides along a track and reaches an end on each beat heard, slowing at the ends as the
    pendulum does (it is the pendulum seen from above). The end it reaches lights up in the colour of the beat."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.swing = display.Swing()
        self.arm = 0.0
        self.accent = True
        self.tick: Tick | None = None
        self.glow = 0.0
        self.setMinimumHeight(44)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_accent(self, accent: bool) -> None:
        self.accent = accent
        self.update()

    def show_position(self, tick: Tick | None, phase: float) -> None:
        arm = self.swing.at(tick, phase)
        if abs(arm - self.arm) > 0.002 or tick != self.tick:
            self.arm, self.tick, self.glow = arm, tick, 1.0 - phase if tick is not None else 0.0
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        ink = self.palette().color(self.foregroundRole())
        left, right, y = 24.0, w - 24.0, h / 2
        tick = self.tick
        color = ACCENT if tick is not None and tick.beat == 0 and self.accent else BEAT
        # la pista, tenue
        faint = QColor(ink)
        faint.setAlphaF(0.25)
        p.setPen(QPen(faint, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(left, y), QPointF(right, y))
        # Los extremos: el que alcanzó el pulso que suena se enciende, y se apaga con el pulso
        for side, x in ((-1, left), (1, right)):
            lit = tick is not None and side == self.swing.side
            mark = QColor(color if lit else faint)
            if lit:
                mark.setAlphaF(0.3 + 0.7 * self.glow)
            p.setPen(QPen(mark, 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(x, y - 12), QPointF(x, y + 12))
        # the marker, where the swing puts it
        x = (left + right) / 2 + self.arm * (right - left) / 2
        p.setPen(QPen(color.darker(130), 1.5))
        p.setBrush(color if tick is not None else Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(x - 7, y - 10, 14, 20), 4, 4)
        p.end()


class PanelView(QWidget):
    """The animations drawn in a panel of their own, above the beats (KIND):

    progress: a ring that fills through the bar, its marks at the beats, the number of the beat in the middle;
    flash: the panel lights up on each beat (the accent brightest) and fades through it, with the number of the
    beat; conductor: a dot that traces a conductor's pattern for the bar, reaching each point as its beat sounds.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.kind = "progress"
        self.beats = 4
        self.accent = True
        self.tick: Tick | None = None
        self.phase = 0.0
        self.setMinimumHeight(160)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def set_bar(self, kind: str, beats: int, accent: bool) -> None:
        self.kind, self.beats, self.accent = kind, beats, accent
        self.update()

    def show_position(self, tick: Tick | None, phase: float) -> None:
        if tick != self.tick or abs(phase - self.phase) > 0.005:
            self.tick, self.phase = tick, phase
            self.update()

    def colour(self) -> QColor:
        """The colour of the beat heard: the accent's or the others'."""
        return ACCENT if self.tick is not None and self.tick.beat == 0 and self.accent else BEAT

    def number(self, p: QPainter, rect: QRectF, size: float, colour: QColor) -> None:
        """The number of the beat heard, large, in the middle of RECT."""
        if self.tick is None:
            return
        font = QFont()
        font.setPixelSize(max(10, int(size)))
        font.setBold(True)
        p.setFont(font)
        p.setPen(colour)
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(self.tick.beat % max(1, self.beats) + 1))

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        ink = self.palette().color(self.foregroundRole())
        faint = QColor(ink)
        faint.setAlphaF(0.2)
        colour = self.colour()
        glow = 1.0 - self.phase if self.tick is not None else 0.0
        if self.kind == "progress":
            # El anillo: la pista tenue, una marca por pulso, y lo que va del compás, desde arriba
            r = min(w, h) / 2 - 12
            ring = QRectF(w / 2 - r, h / 2 - r, 2 * r, 2 * r)
            p.setPen(QPen(faint, 10))
            p.drawEllipse(ring)
            done = display.progress(self.tick, self.beats, self.phase)
            if done > 0:
                p.setPen(QPen(colour, 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
                p.drawArc(ring, 90 * 16, -int(done * 360 * 16))
            p.save()
            p.translate(w / 2, h / 2)
            p.setPen(QPen(ink, 2))
            for k in range(max(1, self.beats)):
                p.save()
                p.rotate(360 * k / max(1, self.beats))
                p.drawLine(QPointF(0, -r - 8), QPointF(0, -r + 8))
                p.restore()
            p.restore()
            self.number(p, ring, r * 0.8, colour)
        elif self.kind == "flash":
            # Todo el panel se enciende con el pulso; el acento, más (los otros, a dos tercios)
            panel = QRectF(8, 6, w - 16, h - 12)
            fill = QColor(colour)
            strength = 1.0 if self.tick is not None and self.tick.beat == 0 and self.accent else 0.65
            fill.setAlphaF(0.08 + 0.85 * strength * glow ** 2)
            p.setPen(QPen(faint, 1))
            p.setBrush(fill)
            p.drawRoundedRect(panel, 14, 14)
            self.number(p, panel, h * 0.55, ink)
        elif self.kind == "conductor":
            # The pattern, faint, in a square; the points of the beats, numbered; the hand, a dot of the beat's colour
            # (el dibujo entero, tan grande como quepa en el panel, sin deformarlo)
            left, top, right, bottom = display.conductor_fit(self.beats)
            scale = min((w - 50) / max(0.1, right - left), (h - 36) / max(0.1, bottom - top))
            x0 = w / 2 - (left + right) / 2 * scale
            y0 = h / 2 - (top + bottom) / 2 * scale

            def at(x: float, y: float) -> QPointF:
                return QPointF(x0 + x * scale, y0 + y * scale)

            # (una sola línea, suave y cerrada: con trazos sueltos, sus puntas tenues se superponían en cuentas)
            points = display.conductor_path(self.beats, steps=64)
            path = QPainterPath(at(*points[0]))
            for point in points[1:]:
                path.lineTo(at(*point))
            path.closeSubpath()
            p.setPen(QPen(faint, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
            font = QFont()
            font.setPixelSize(11)
            p.setFont(font)
            for k, (x, y) in enumerate(display.conductor_points(self.beats)):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(faint)
                p.drawEllipse(at(x, y), 4, 4)
                p.setPen(ink)
                p.drawText(at(x, y) + QPointF(7, 14), str(k + 1))
            hand = at(*display.conductor_at(self.tick, self.beats, self.phase))
            p.setPen(QPen(colour.darker(130), 1.5))
            p.setBrush(colour if self.tick is not None else Qt.BrushStyle.NoBrush)
            p.drawEllipse(hand, 9, 9)
        p.end()


class PendulumView(QWidget):
    """The pendulum of a mechanical metronome: a rod on a pivot at the bottom, which reaches a side on each beat
    heard. Its weight sits high on the rod for a slow tempo and low for a fast one, and lights up in the colour of
    the beat (the accent's, or the others') and fades through it."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.swing = display.Swing()
        self.arm = 0.0  # de -1 (izquierda) a 1 (derecha)
        self.bpm = tempo.DEFAULT_BPM
        self.accent = True
        self.tick: Tick | None = None
        self.glow = 0.0
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def set_tempo(self, bpm: int, accent: bool) -> None:
        self.bpm, self.accent = bpm, accent
        self.update()

    def show_position(self, tick: Tick | None, phase: float) -> None:
        arm = self.swing.at(tick, phase)
        # (solo se vuelve a pintar si algo se movió de verdad)
        if abs(arm - self.arm) > 0.002 or tick != self.tick:
            self.arm, self.tick, self.glow = arm, tick, 1.0 - phase if tick is not None else 0.0
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        pivot = QPointF(w / 2, h - 10)
        length = max(20.0, h - 26)
        ink = self.palette().color(self.foregroundRole())
        # La escala: un arco tenue por donde pasa la punta, con una marca en el centro y en cada lado
        faint = QColor(ink)
        faint.setAlphaF(0.25)
        p.setPen(QPen(faint, 1.5))
        radius = length + 6
        span = display.SWING
        p.drawArc(QRectF(pivot.x() - radius, pivot.y() - radius, 2 * radius, 2 * radius),
                  int((90 - span) * 16), int(2 * span * 16))
        p.save()
        p.translate(pivot)
        for angle in (-span, 0.0, span):
            p.save()
            p.rotate(angle)
            p.drawLine(QPointF(0, -radius + 4), QPointF(0, -radius - 4))
            p.restore()
        # la varilla, inclinada según el brazo
        p.rotate(self.arm * span)
        p.setPen(QPen(ink, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(0, 0), QPointF(0, -length))
        # The weight: where the tempo puts it, lit in the colour of the beat heard
        y = -length * (0.25 + 0.7 * display.weight_height(self.bpm))
        tick = self.tick
        color = ACCENT if tick is not None and tick.beat == 0 and self.accent else BEAT
        p.setPen(QPen(color, 2))
        if tick is not None:
            fill = QColor(color)
            fill.setAlphaF(0.25 + 0.75 * self.glow)
            p.setBrush(fill)
        else:
            p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(-15, y - 9, 30, 18), 4, 4)
        p.restore()
        # el eje, encima de todo
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(ink)
        p.drawEllipse(pivot, 5, 5)
        p.end()


class SettingsDialog(QDialog):
    """The less frequent settings: the output, the keep-awake noise, the volume boost and the language."""

    def __init__(self, s: Settings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Settings"))
        form = QFormLayout(self)
        self.device = QComboBox()
        self.device.addItem(tr("Default output"), None)
        for index, name, rate in engine.output_devices():
            self.device.addItem(f"{name} ({rate} Hz)", name)
        self.device.setCurrentIndex(max(0, self.device.findData(s.device)))
        form.addRow(tr("Output device"), self.device)
        self.keep_awake = QCheckBox(tr("Keep Bluetooth headphones awake"))
        self.keep_awake.setToolTip(tr("A very faint noise between the clicks, so that headphones that fall "
                                      "silent in silence do not swallow them"))
        self.keep_awake.setChecked(s.keep_awake)
        form.addRow("", self.keep_awake)
        # Por cuánto multiplica el refuerzo (la casilla Refuerzo, junto al volumen, lo enciende)
        self.boost_factor = QComboBox()
        for factor in settings_mod.BOOSTS:
            self.boost_factor.addItem(f"×{display.factor_text(factor)}", factor)
        self.boost_factor.setCurrentIndex(max(0, self.boost_factor.findData(s.boost_factor)))
        self.boost_factor.setToolTip(tr("How much Boost, beside the volume, multiplies the clicks"))
        form.addRow(tr("Volume boost"), self.boost_factor)
        self.language = QComboBox()
        self.language.addItem(tr("The system's"), "")
        for code, name in interface.names().items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(max(0, self.language.findData(s.language)))
        form.addRow(tr("Language"), self.language)
        note = QLabel(tr("The language changes the next time the program starts."))
        note.setWordWrap(True)
        form.addRow("", note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def apply_to(self, s: Settings) -> Settings:
        return replace(s, device=self.device.currentData(), keep_awake=self.keep_awake.isChecked(),
                       boost_factor=self.boost_factor.currentData(),
                       language=self.language.currentData()).validated()


class Window(QMainWindow):
    def __init__(self, s: Settings, factory=Metronome, save: bool = True) -> None:
        super().__init__()
        self._s = s.validated()
        self.factory = factory
        self.save = save
        self.metronome: Metronome | None = None
        self.tapper = tempo.TapTempo()
        self._loading = False
        self.setWindowTitle("py-metronome")
        self.build()
        self.load_controls(self._s)
        # The screen is brought up to date some 60 times a second
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)

    # --- la construcción ---

    def build(self) -> None:
        central = QWidget()
        central.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # el tempo, en grande
        self.bpm_label = QLabel()
        font = QFont()
        font.setPointSize(54)
        font.setBold(True)
        self.bpm_label.setFont(font)
        self.bpm_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.bpm_label)
        self.marking = QLabel()
        self.marking.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.marking)

        # Tempo: the slider, the buttons and the box
        row = QHBoxLayout()
        self.slower = QPushButton("−")
        self.slower.setToolTip(tr("Slower by 1 BPM"))
        self.slower.clicked.connect(lambda: self.change(bpm=tempo.clamp(self._s.bpm - 1)))
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(tempo.MIN_BPM, tempo.MAX_BPM)
        self.slider.valueChanged.connect(lambda v: self.change(bpm=v))
        self.faster = QPushButton("+")
        self.faster.setToolTip(tr("Faster by 1 BPM"))
        self.faster.clicked.connect(lambda: self.change(bpm=tempo.clamp(self._s.bpm + 1)))
        self.bpm_box = QSpinBox()
        self.bpm_box.setRange(tempo.MIN_BPM, tempo.MAX_BPM)
        self.bpm_box.setSuffix(" BPM")
        self.bpm_box.valueChanged.connect(lambda v: self.change(bpm=v))
        for b in (self.slower, self.faster):
            b.setFixedWidth(36)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        row.addWidget(self.slower)
        row.addWidget(self.slider, 1)
        row.addWidget(self.faster)
        row.addWidget(self.bpm_box)
        layout.addLayout(row)

        # el péndulo (se oculta en el menú, o con la P) y los pulsos
        self.pendulum = PendulumView()
        layout.addWidget(self.pendulum, 2)
        self.sweep = SweepView()
        layout.addWidget(self.sweep)
        self.panel = PanelView()
        layout.addWidget(self.panel, 2)
        self.beat_view = BeatView()
        layout.addWidget(self.beat_view, 1)
        self.bar_label = QLabel()
        self.bar_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.bar_label)

        # Empezar y Marcar (sin foco: la barra espaciadora es de la ventana entera)
        row = QHBoxLayout()
        self.play_button = QPushButton()
        self.play_button.setMinimumHeight(40)
        self.play_button.clicked.connect(self.toggle)
        self.tap_button = QPushButton(tr("Tap"))
        self.tap_button.setMinimumHeight(40)
        self.tap_button.setToolTip(tr("Tap with the beat a few times: the tempo is measured (T)"))
        self.tap_button.clicked.connect(self.tap)
        for b in (self.play_button, self.tap_button):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        row.addWidget(self.play_button, 2)
        row.addWidget(self.tap_button, 1)
        layout.addLayout(row)

        # the bar and the sound
        form = QFormLayout()
        self.beats = QSpinBox()
        self.beats.setRange(1, settings_mod.MAX_BEATS)
        self.beats.valueChanged.connect(lambda v: self.change(beats=v))
        form.addRow(tr("Beats in a bar"), self.beats)
        self.subdivision = QComboBox()
        for n in settings_mod.SUBDIVISIONS:
            self.subdivision.addItem(tr(display.SUBDIVISION_LABELS[n]), n)
        self.subdivision.currentIndexChanged.connect(
            lambda: self.change(subdivision=self.subdivision.currentData()))
        form.addRow(tr("Subdivision"), self.subdivision)
        self.accent = QCheckBox(tr("Accent the first beat"))
        self.accent.toggled.connect(lambda on: self.change(accent=on))
        form.addRow("", self.accent)
        self.sound = QComboBox()
        for key in sounds.SOUNDS:
            self.sound.addItem(tr(display.SOUND_LABELS[key]), key)
        self.sound.currentIndexChanged.connect(lambda: self.change(sound=self.sound.currentData()))
        form.addRow(tr("Sound"), self.sound)
        volume_row = QHBoxLayout()
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.valueChanged.connect(lambda v: self.change(volume=v / 100))
        self.volume_label = QLabel()
        self.volume_label.setMinimumWidth(48)
        # El refuerzo: los golpes por el factor de los ajustes; la barra conserva su número
        self.boost = QCheckBox(tr("Boost"))
        self.boost.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.boost.toggled.connect(lambda on: self.change(boost=on))
        volume_row.addWidget(self.volume, 1)
        volume_row.addWidget(self.volume_label)
        volume_row.addWidget(self.boost)
        form.addRow(tr("Volume"), volume_row)
        layout.addLayout(form)

        self.status = QLabel()
        self.statusBar().addWidget(self.status, 1)
        # Las cajas de números dejan pasar las letras de los atajos
        self.letters = LettersPass(self)
        for box in (self.bpm_box, self.beats):
            box.installEventFilter(self.letters)
            box.lineEdit().installEventFilter(self.letters)

        # Menus, and the keys of the whole window
        menu = self.menuBar().addMenu(tr("&Metronome"))
        # (Space is shown here but handled in keyPressEvent: as a shortcut it took the key away from the check
        # box. The letters T, P, V and D are real shortcuts of the window: in keyPressEvent the boxes of the sound
        # and of the beats swallowed them, and no control here needs a letter)
        self.play_action = QAction(tr("Start / stop") + "\t" + QKeySequence(Qt.Key.Key_Space).toString(
            QKeySequence.SequenceFormat.NativeText), self)
        self.play_action.triggered.connect(self.toggle)
        menu.addAction(self.play_action)
        tap = QAction(tr("Tap the tempo"), self)
        tap.setShortcut(QKeySequence("T"))
        tap.triggered.connect(self.tap)
        menu.addAction(tap)
        # Las marcas de los pulsos (círculos y puntos), que pueden ocultarse; la D
        self.beats_action = QAction(tr("Show the beats"), self)
        self.beats_action.setCheckable(True)
        self.beats_action.setShortcut(QKeySequence("D"))
        self.beats_action.toggled.connect(lambda on: self.change(show_beats=on))
        menu.addAction(self.beats_action)
        # el refuerzo, sin entrada en el menú (su casilla está junto al volumen): solo la V
        boost = QAction(tr("Boost"), self)
        boost.setShortcut(QKeySequence("V"))
        boost.triggered.connect(lambda: self.change(boost=not self._s.boost))
        self.addAction(boost)
        # La animación, una de varias (la P pasa a la siguiente)
        animations = menu.addMenu(tr("&Animation"))
        group = QActionGroup(self)
        self.animation_actions: dict[str, QAction] = {}
        for kind in settings_mod.ANIMATIONS:
            action = animations.addAction(tr(display.ANIMATION_LABELS[kind]))
            action.setCheckable(True)
            group.addAction(action)
            action.triggered.connect(lambda _=False, k=kind: self.change(animation=k))
            self.animation_actions[kind] = action
        animations.addSeparator()
        hint = animations.addAction(tr("The next one"))
        hint.setShortcut(QKeySequence("P"))
        hint.triggered.connect(lambda: self.apply(display.step(self._s, "animation").validated()))
        menu.addSeparator()
        prefs = QAction(tr("Settings…"), self)
        prefs.setShortcut(QKeySequence.StandardKey.Preferences)
        prefs.triggered.connect(self.open_settings)
        menu.addAction(prefs)
        menu.addSeparator()
        quit_ = QAction(tr("Quit"), self)
        quit_.setShortcut(QKeySequence.StandardKey.Quit)
        quit_.triggered.connect(self.close)
        menu.addAction(quit_)
        help_menu = self.menuBar().addMenu(tr("&Help"))
        about = QAction(tr("About py-metronome"), self)
        about.triggered.connect(self.about)
        help_menu.addAction(about)

    def keyPressEvent(self, event) -> None:
        """The keys that no control took: Space, the arrows and Page Up / Page Down (the letters are shortcuts)."""
        key = event.key()
        if key == Qt.Key.Key_Space and not event.isAutoRepeat():
            self.toggle()
        elif key in STEPS:
            self.apply(display.step(self._s, STEPS[key]).validated())
        else:
            super().keyPressEvent(event)

    def load_controls(self, s: Settings) -> None:
        """Puts S in the controls without each of them reporting a change."""
        self._loading = True
        try:
            self.bpm_label.setText(str(s.bpm))
            self.marking.setText(f"BPM · {tempo.marking(s.bpm)}")
            self.slider.setValue(s.bpm)
            self.bpm_box.setValue(s.bpm)
            self.beats.setValue(s.beats)
            self.subdivision.setCurrentIndex(self.subdivision.findData(s.subdivision))
            self.accent.setChecked(s.accent)
            self.sound.setCurrentIndex(self.sound.findData(s.sound))
            self.volume.setValue(round(s.volume * 100))
            self.volume_label.setText(f"{round(s.volume * 100)} %")
            self.boost.setChecked(s.boost)
            self.show_boost(s)
            self.beat_view.set_bar(s.beats, s.subdivision, s.accent)
            self.pendulum.set_tempo(s.bpm, s.accent)
            # solo la animación elegida (la pelota va en los pulsos mismos)
            self.pendulum.setVisible(s.animation == "pendulum")
            self.sweep.setVisible(s.animation == "sweep")
            self.panel.setVisible(s.animation in ("progress", "flash", "conductor"))
            self.panel.set_bar(s.animation, s.beats, s.accent)
            self.sweep.set_accent(s.accent)
            self.beat_view.set_ball(s.animation == "ball")
            # (sin las marcas de los pulsos, su sitio se queda solo si la pelota salta por él)
            self.beat_view.set_marks(s.show_beats)
            self.beat_view.setVisible(s.show_beats or s.animation == "ball")
            self.beats_action.setChecked(s.show_beats)
            self.animation_actions[s.animation].setChecked(True)
        finally:
            self._loading = False
        self.play_button.setText(tr("Stop") if self.playing else tr("Start"))

    def show_boost(self, s: Settings) -> None:
        """The tooltips of the volume and of Boost; where the boost makes the clicks distort, the volume's number
        in red (as in py-slowdown)."""
        factor = display.factor_text(s.boost_factor)
        self.boost.setToolTip(tr("Volume boost: the clicks times {factor}, louder (they may distort); the volume "
                                 "keeps its number. Settings changes how much (V)", factor=factor))
        tip = tr("Volume: {percent} %", percent=round(s.volume * 100))
        if s.boost:
            tip += " " + tr("(boosted: the clicks times {factor})", factor=factor)
        if s.distorts():
            tip += " " + tr("(the loudest clicks are cut off: they may distort)")
        self.volume_label.setStyleSheet("color: #d03030; font-weight: bold;" if s.distorts() else "")
        self.volume.setToolTip(tip)
        self.volume_label.setToolTip(tip)

    # --- los cambios ---

    @property
    def settings(self) -> Settings:
        return self._s

    def change(self, **values) -> None:
        if self._loading:
            return
        self.apply(replace(self._s, **values).validated())

    def apply(self, new: Settings) -> None:
        device_changed = new.device != self._s.device
        self._s = new
        self.load_controls(new)
        if self.save:
            settings_mod.save(new)
        if self.metronome is not None:
            # otra salida pide abrirla de nuevo; lo demás se oye desde el golpe siguiente
            if device_changed:
                self.stop()
                self.start()
            else:
                self.metronome.configure(new)

    def tap(self) -> None:
        bpm = self.tapper.tap()
        if bpm is None:
            self.status.setText(tr("tap again"))
            return
        self.status.setText(tr("tapped: {bpm} BPM", bpm=bpm))
        self.change(bpm=bpm)

    def open_settings(self) -> None:
        dlg = SettingsDialog(self._s, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.apply(dlg.apply_to(self._s))

    def about(self) -> None:
        QMessageBox.about(self, tr("About py-metronome"),
                          f"<b>py-metronome {__version__}</b><p>"
                          + tr("A metronome with accents, subdivisions and tap tempo.")
                          + "</p><p>Nicolas Vaughan &lt;nicolasvaughan@proton.me&gt;<br>"
                          + tr("GNU General Public License, version 3 or later.") + "</p>")

    # --- el sonido ---

    @property
    def playing(self) -> bool:
        return self.metronome is not None

    def toggle(self) -> None:
        if self.playing:
            self.stop()
        else:
            self.start()

    def start(self) -> bool:
        metronome = self.factory(self._s)
        try:
            metronome.start()
        except Exception as exc:  # noqa: BLE001 (PortAudio levanta varios tipos)
            self.status.setText(tr("Cannot open the output: {error}", error=exc))
            return False
        self.metronome = metronome
        name = getattr(metronome, "device_name", "") or tr("default output")
        self.status.setText(f"{name} · {metronome.rate} Hz")
        self.play_button.setText(tr("Stop"))
        return True

    def stop(self) -> None:
        if self.metronome is not None:
            self.metronome.stop()
            self.metronome = None
        self.play_button.setText(tr("Start"))
        self.beat_view.show_tick(None, 0.0)
        self.pendulum.show_position(None, 0.0)
        self.sweep.show_position(None, 0.0)
        self.panel.show_position(None, 0.0)
        self.bar_label.setText("")

    def closeEvent(self, event) -> None:
        self.timer.stop()
        self.stop()
        super().closeEvent(event)

    # --- la pantalla ---

    def tick(self) -> None:
        m = self.metronome
        if m is None:
            return
        t, phase = m.position(time.monotonic())
        if t is None:
            return
        # the glow goes from 1 down to 0 between one beat and the next; the pendulum crosses over in that time
        self.beat_view.show_tick(t, 1.0 - phase)
        self.pendulum.show_position(t, phase)
        self.sweep.show_position(t, phase)
        self.panel.show_position(t, phase)
        self.bar_label.setText(tr("bar {number}", number=t.bar + 1))


def translate_qt(app) -> None:
    """Qt's own words (OK, Cancel) in the language of the interface (as in py-tuner)."""
    from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator

    code = interface.current()
    if code == interface.REFERENCE:
        return
    QLocale.setDefault(QLocale(code))
    translator = QTranslator(app)
    if translator.load(f"qtbase_{code}", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
        app._qt_translator = translator  # (que el recolector no se lo lleve)


def run(s: Settings, factory=Metronome) -> int:
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("py-metronome")
    app.setDesktopFileName("py-metronome")
    translate_qt(app)
    if ICON.is_file():
        app.setWindowIcon(QIcon(str(ICON)))
    win = Window(s, factory)
    # (más alta con el péndulo)
    win.resize(460, WINDOW_HEIGHTS.get(s.animation, 560))
    win.show()
    # (el foco, en la ventana y no en una casilla: así las flechas y el espacio llegan a ella)
    win.centralWidget().setFocus()
    code = app.exec()
    # The window is deleted here, with Qt still whole: its lambdas make reference cycles, and Python destroyed
    # it after the application, which crashed the process as it ended (as py-tuner learnt)
    win.stop()
    import shiboken6

    shiboken6.delete(win)
    return code
