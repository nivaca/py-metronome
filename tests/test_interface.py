"""Cada texto del programa está en el archivo en español, con las mismas {partes}, y nada más."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from py_metronome import interface

SOURCE = Path(interface.__file__).parent


def program_texts() -> set[str]:
    texts = set()
    for path in SOURCE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr"
                    and node.args and isinstance(node.args[0], ast.Constant)):
                texts.add(interface.key_of(node.args[0].value))
    # Los que tr() recibe por nombre: la ayuda, las teclas y las listas
    from py_metronome import app, display, tui

    texts.update(interface.key_of(t) for t in (app.DESCRIPTION, app.EPILOG, *tui.KEYS,
                                                *display.SUBDIVISION_LABELS.values(),
                                                *display.SOUND_LABELS.values(),
                                                *display.ANIMATION_LABELS.values()))
    texts.update(what for _, what in tui.KEY_ROWS)
    texts.update(interface.key_of(t) for t in interface.ARGPARSE_TEXTS)
    return texts


def test_spanish_is_complete():
    spanish = interface.read("es")
    program = program_texts()
    assert sorted(program - set(spanish)) == []
    assert sorted(set(spanish) - program) == []


def test_same_parts():
    part = re.compile(r"\{(\w+)\}")
    for english, spanish in interface.read("es").items():
        assert set(part.findall(english)) == set(part.findall(spanish)), english


def test_each_text_once():
    text = (interface.FOLDER / "es.xml").read_text(encoding="utf-8")
    keys = re.findall(r"<en>(.*?)</en>", text, re.DOTALL)
    assert len(keys) == len(set(keys))


def test_key_help_keeps_its_separators():
    """The help of the keys is cut at three spaces: the translation keeps them."""
    from py_metronome import tui

    interface.use("es")
    try:
        for half in tui.KEYS:
            assert len(interface.tr(half).split("   ")) == len(half.split("   "))
    finally:
        interface.use("en")


def test_use_and_tr():
    interface.use("es")
    try:
        assert interface.tr("Triplets") == "Tresillos"
        assert interface.tr("bar {number}", number=3) == "compás 3"
        assert interface.tr("not a known text") == "not a known text"
        assert interface.names()["es"] == "Español"
        assert interface.number("2.06") == "2,06"
    finally:
        interface.use("en")
    assert interface.tr("Triplets") == "Triplets"
