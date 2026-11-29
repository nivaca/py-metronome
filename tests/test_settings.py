"""La configuración: los valores de fábrica, los que no sirven, y el archivo."""

from __future__ import annotations

import json
from dataclasses import asdict

import pytest

from py_metronome import settings
from py_metronome.settings import Settings


def test_defaults_are_valid():
    s = Settings()
    assert s.validated() == s
    assert (s.bpm, s.beats, s.subdivision, s.accent, s.sound) == (120, 4, 1, True, "wood")


def test_bad_values_go_back_to_the_defaults():
    bad = Settings(bpm=5, beats=0, subdivision=5, accent="yes", sound="bell", volume=2.0, device=3,
                   keep_awake=None, language="xx")
    assert bad.validated() == Settings()
    # un booleano no vale como número
    assert Settings(bpm=True, beats=False).validated() == Settings()
    assert Settings(volume="0.5").validated().volume == 0.5


def test_round_trip(config_home):
    s = Settings(bpm=72, beats=7, subdivision=3, accent=False, sound="click", volume=0.35, device="USB",
                 keep_awake=False, language="es")
    settings.save(s)
    assert settings.path() == config_home / "py-metronome" / "settings.json"
    assert settings.load() == s
    assert not settings.path().with_suffix(".tmp").exists()


def test_missing_broken_and_foreign_files(config_home):
    assert settings.load() == Settings()
    where = settings.path()
    where.parent.mkdir(parents=True)
    where.write_text("{not json", encoding="utf-8")
    assert settings.load() == Settings()
    where.write_text("[1, 2]", encoding="utf-8")
    assert settings.load() == Settings()
    # unknown keys are ignored, bad values replaced, good ones kept
    where.write_text(json.dumps({"bpm": 90, "colour": "red", "beats": 99}), encoding="utf-8")
    assert asdict(settings.load()) == {**asdict(Settings()), "bpm": 90}


def test_boost():
    """El refuerzo multiplica el volumen por su factor; un factor que no es de BOOSTS vuelve al de siempre."""
    s = Settings(volume=0.5, boost=True, boost_factor=1.5)
    assert s.gain() == 0.75 and not s.distorts()
    assert Settings(volume=0.8, boost=True).gain() == pytest.approx(1.44) and Settings(volume=0.8, boost=True).distorts()
    assert Settings(volume=0.8, boost_factor=3.0).gain() == 0.8  # apagado, el factor no cuenta
    assert Settings(boost_factor=1.7).validated().boost_factor == settings.BOOST
    assert Settings(boost_factor=2).validated().boost_factor == 2.0
    assert Settings(boost="yes").validated().boost is False


def test_animation():
    assert Settings().animation == "pendulum"
    assert Settings(animation="fireworks").validated().animation == "pendulum"
    assert Settings(animation="none").validated().animation == "none"
