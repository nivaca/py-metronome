"""La ventana, fuera de la pantalla y con un metrónomo sin tarjeta de sonido."""

from __future__ import annotations

import time

import pytest
from conftest import BrokenMetronome, FakeMetronome

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from py_metronome import settings
from py_metronome.gui import window
from py_metronome.settings import Settings


@pytest.fixture
def win():
    app = QApplication.instance() or QApplication([])
    w = window.Window(Settings(bpm=300, keep_awake=False), FakeMetronome)
    w.show()
    # (los atajos de letras solo valen en la ventana activa, como cuando se escribe en ella)
    w.activateWindow()
    app.processEvents()
    yield w
    w.close()
    w.deleteLater()
    app.processEvents()


def wait(seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.005)


def test_controls_show_the_settings(win):
    assert win.bpm_label.text() == "300"
    assert "Prestissimo" in win.marking.text()
    assert win.slider.value() == 300 and win.bpm_box.value() == 300
    assert win.beats.value() == 4 and win.accent.isChecked()
    assert win.play_button.text() == "Start"


def test_changes_are_saved_and_shown(win):
    win.bpm_box.setValue(90)
    assert win.settings.bpm == 90 and win.slider.value() == 90 and win.bpm_label.text() == "90"
    assert "Andante" in win.marking.text()
    win.beats.setValue(7)
    win.subdivision.setCurrentIndex(win.subdivision.findData(3))
    win.accent.setChecked(False)
    win.sound.setCurrentIndex(win.sound.findData("beep"))
    win.volume.setValue(40)
    saved = settings.load()
    assert (saved.bpm, saved.beats, saved.subdivision, saved.accent, saved.sound, saved.volume) == (
        90, 7, 3, False, "beep", 0.4)
    assert win.volume_label.text() == "40 %"
    assert (win.beat_view.beats, win.beat_view.subdivision, win.beat_view.accent) == (7, 3, False)


def test_buttons_and_keys(win):
    win.faster.click()
    assert win.settings.bpm == 300  # ya en el máximo
    win.slower.click()
    assert win.settings.bpm == 299
    central = win.centralWidget()
    central.setFocus()
    QTest.keyClick(central, Qt.Key.Key_PageDown)
    assert win.settings.bpm == 289
    QTest.keyClick(central, Qt.Key.Key_Left)
    assert win.settings.bpm == 288
    QTest.keyClick(central, Qt.Key.Key_Right)
    assert win.settings.bpm == 289
    QTest.keyClick(central, Qt.Key.Key_PageUp)
    assert win.settings.bpm == 299
    # ↑ y ↓, el volumen de diez en diez, y la barra del volumen lo sigue
    volume = win.settings.volume
    QTest.keyClick(central, Qt.Key.Key_Down)
    assert win.settings.volume == round(volume - 0.1, 2)
    assert win.volume.value() == round((volume - 0.1) * 100)
    QTest.keyClick(central, Qt.Key.Key_Up)
    assert win.settings.volume == volume
    assert win.settings.bpm == 299


def test_controls_keep_their_keys(win):
    """The arrows and the space of the whole window do not steal those of the boxes and the check box."""
    win.activateWindow()
    win.bpm_box.setValue(100)
    win.bpm_box.setFocus()
    QTest.keyClick(win.bpm_box, Qt.Key.Key_Up)
    assert win.settings.bpm == 101
    win.beats.setFocus()
    QTest.keyClick(win.beats, Qt.Key.Key_Up)
    assert win.settings.beats == 5 and win.settings.bpm == 101
    win.subdivision.setFocus()
    QTest.keyClick(win.subdivision, Qt.Key.Key_Down)
    assert win.settings.subdivision == 2 and win.settings.bpm == 101
    win.accent.setFocus()
    QTest.keyClick(win.accent, Qt.Key.Key_Space)
    assert not win.settings.accent and not win.playing


def test_play_shows_the_beats(win):
    win.play_button.click()
    assert win.playing and win.play_button.text() == "Stop"
    assert "fake" in win.status.text()
    seen = set()
    end = time.monotonic() + 1.5
    while time.monotonic() < end:
        wait(0.02)
        if win.beat_view.tick is not None:
            seen.add(win.beat_view.tick.beat)
            assert 0.0 <= win.beat_view.glow <= 1.0
    assert seen == {0, 1, 2, 3}
    assert win.bar_label.text().startswith("bar ")
    # a change while it plays reaches the metronome
    win.beats.setValue(3)
    assert win.metronome.settings.beats == 3
    win.play_button.click()
    assert not win.playing and win.play_button.text() == "Start" and win.beat_view.tick is None


def test_space_starts_and_stops(win):
    central = win.centralWidget()
    central.setFocus()
    QTest.keyClick(central, Qt.Key.Key_Space)
    assert win.playing
    QTest.keyClick(central, Qt.Key.Key_T)
    assert win.status.text() == "tap again"
    QTest.keyClick(central, Qt.Key.Key_Space)
    assert not win.playing


def test_tap(win):
    win.tap()
    assert win.status.text() == "tap again"
    win.tapper.times = [time.monotonic() - 1.0, time.monotonic() - 0.5]
    win.tap()
    assert win.settings.bpm == 120 and "120 BPM" in win.status.text()


def test_no_output():
    QApplication.instance() or QApplication([])
    w = window.Window(Settings(), BrokenMetronome, save=False)
    assert not w.start()
    assert "Cannot open the output: no output device" in w.status.text()
    assert not w.playing
    w.close()


def test_settings_dialog(win, monkeypatch):
    monkeypatch.setattr(window.engine, "output_devices", lambda: [(4, "USB Speakers", 44100)])
    dlg = window.SettingsDialog(win.settings, win)
    assert dlg.device.count() == 2 and dlg.device.currentData() is None
    dlg.device.setCurrentIndex(1)
    dlg.keep_awake.setChecked(True)
    dlg.language.setCurrentIndex(dlg.language.findData("es"))
    s = dlg.apply_to(win.settings)
    assert (s.device, s.keep_awake, s.language) == ("USB Speakers", True, "es")
    # otra salida, mientras suena: se abre de nuevo
    win.start()
    before = FakeMetronome.started
    win.apply(s)
    assert FakeMetronome.started == before + 1 and win.playing
    win.stop()


def test_beat_view_paints():
    QApplication.instance() or QApplication([])
    view = window.BeatView()
    view.resize(400, 120)
    view.set_bar(5, 4, True)
    from py_metronome.engine import Tick

    view.show_tick(Tick(0, 0, 2, 1), 0.5)
    image = view.grab()
    assert not image.isNull()


def test_boost(win):
    """Boost multiplies the clicks and keeps the volume's number; V does the same; where the clicks are cut off,
    the number is red. Settings changes the factor."""
    win.change(volume=0.5)
    win.boost.setChecked(True)
    assert win.settings.boost and win.settings.gain() == pytest.approx(0.9)
    assert win.volume.value() == 50
    assert "times 1.8" in win.boost.toolTip()
    assert "#d03030" not in win.volume_label.styleSheet()
    win.change(volume=0.8)
    assert "#d03030" in win.volume_label.styleSheet() and "cut off" in win.volume.toolTip()
    central = win.centralWidget()
    central.setFocus()
    QTest.keyClick(central, Qt.Key.Key_V)
    assert not win.settings.boost and not win.boost.isChecked() and win.volume_label.styleSheet() == ""
    dlg = window.SettingsDialog(win.settings, win)
    assert dlg.boost_factor.currentData() == 1.8
    dlg.boost_factor.setCurrentIndex(dlg.boost_factor.findData(2.5))
    win.apply(dlg.apply_to(win.settings))
    assert win.settings.boost_factor == 2.5 and "times 2.5" in win.boost.toolTip()


def test_pendulum(win):
    """The pendulum swings while it plays and stands up when stopped; P or the menu Animation choose another
    animation, or none (saved)."""
    assert win.pendulum.isVisible() and win.animation_actions["pendulum"].isChecked()
    win.start()
    wait(0.6)
    assert win.pendulum.tick is not None and abs(win.pendulum.arm) > 0
    win.stop()
    assert win.pendulum.arm == 0.0 and win.pendulum.tick is None
    central = win.centralWidget()
    central.setFocus()
    QTest.keyClick(central, Qt.Key.Key_P)
    assert win.settings.animation == "ball" and not win.pendulum.isVisible() and win.beat_view.ball
    assert win.animation_actions["ball"].isChecked() and not win.animation_actions["pendulum"].isChecked()
    QTest.keyClick(central, Qt.Key.Key_P)
    assert win.settings.animation == "sweep" and win.sweep.isVisible() and not win.beat_view.ball
    # Bar progress, flash and conductor share a panel
    for kind in ("progress", "flash", "conductor"):
        QTest.keyClick(central, Qt.Key.Key_P)
        assert win.settings.animation == kind and win.panel.isVisible() and win.panel.kind == kind
        assert not win.sweep.isVisible()
    QTest.keyClick(central, Qt.Key.Key_P)
    assert win.settings.animation == "none" and not win.panel.isVisible() and not win.pendulum.isVisible()
    win.animation_actions["pendulum"].trigger()
    assert win.settings.animation == "pendulum" and win.pendulum.isVisible()
    assert settings.load().animation == "pendulum"
    # (pinta sin errores, también parado)
    win.pendulum.grab()


def test_letters_work_from_every_control(win):
    """T, P, V and D are shortcuts of the whole window: no box swallows them (P did, in the box of the beats and
    in that of the sound), and the number boxes still take their numbers and arrows."""
    app = QApplication.instance()
    win.activateWindow()
    for control in (win.centralWidget(), win.sound, win.subdivision, win.beats, win.bpm_box, win.volume, win.accent):
        control.setFocus()
        app.processEvents()
        before = (win.settings.animation, win.settings.show_beats, win.settings.boost)
        for key in (Qt.Key.Key_P, Qt.Key.Key_D, Qt.Key.Key_V):
            QTest.keyClick(app.focusWidget(), key)
        after = (win.settings.animation, win.settings.show_beats, win.settings.boost)
        assert after[0] != before[0] and after[1:] == (not before[1], not before[2]), type(control).__name__
    win.beats.setFocus()
    beats = win.settings.beats
    QTest.keyClick(win.beats, Qt.Key.Key_Up)
    assert win.settings.beats == beats + 1


def test_beat_marks_can_be_hidden(win):
    """D or the menu hide the circles; the ball still hops where they were."""
    win.beats_action.trigger()
    assert not win.settings.show_beats and not win.beat_view.isVisible()
    win.change(animation="ball")
    assert win.beat_view.isVisible() and not win.beat_view.marks
    win.beat_view.grab()
    win.change(show_beats=True)
    assert win.beat_view.marks and win.beats_action.isChecked()
