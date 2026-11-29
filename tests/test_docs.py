"""La documentación sigue al programa: la versión, las teclas, y la forma de las dos descripciones."""

from __future__ import annotations

import re
from pathlib import Path

from py_metronome import __version__, interface, tui

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = ["Análisis", "Diseño", "Implementación", "Validación", "Plataforma", "Ambiente"]


def test_version_everywhere():
    assert f'version = "{__version__}"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for name in ("CHANGELOG.md", "CHANGELOG_es.md"):
        first = re.search(r"^## (\S+)", (ROOT / name).read_text(encoding="utf-8"), re.MULTILINE)
        assert first and first.group(1) == __version__, name
    title = (ROOT / "docs" / "DESCRIPCIÓN_es.md").read_text(encoding="utf-8").splitlines()[0]
    assert title == f"# py-metronome {__version__}: descripción"


def test_spanish_description_has_its_six_sections():
    text = (ROOT / "docs" / "DESCRIPCIÓN_es.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (.+)$", text, re.MULTILINE) == SECTIONS
    # cada sección, a lo sumo 4000 caracteres
    for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        assert len(part) <= 4000, part.splitlines()[0]


def test_english_description_shape():
    lines = (ROOT / "docs" / "DESCRIPTION.md").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "How py-metronome was made" and set(lines[1]) == {"="}
    text = "\n".join(lines)
    assert "Universidad de los Andes, Bogotá, Colombia." in text
    assert re.search(r"^Testing\n-------$", text, re.MULTILINE)


def test_readmes_list_every_key():
    english = (ROOT / "README.md").read_text(encoding="utf-8")
    for key, what in tui.KEY_ROWS:
        assert what in english, what
    interface.use("es")
    try:
        spanish = (ROOT / "README_es.md").read_text(encoding="utf-8")
        for key, what in tui.KEY_ROWS:
            assert interface.tr(what) in spanish, what
    finally:
        interface.use("en")


def test_only_the_project_email():
    for path in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md"), ROOT / "pyproject.toml"]:
        for address in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", path.read_text(encoding="utf-8")):
            assert address == "nicolasvaughan@proton.me", path
