"""Pruebas de las bibliotecas de X11 que lleva la AppImage: cómo tools/bundle-appimage.py las saca de los
paquetes de Debian, y cómo las carga packaging/appimage/x11_libs.py (al final del sitecustomize.py de su
Python). No se descarga nada: los paquetes son de mentira."""

from __future__ import annotations

import ctypes.util
import hashlib
import importlib.util
import io
import os
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "packaging" / "appimage" / "x11_libs.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_deb(files: dict[str, bytes], links: dict[str, str]) -> bytes:
    """A Debian package with FILES {path: bytes} and LINKS {path: target} in its data.tar.xz."""
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:xz") as t:
        for path, contents in files.items():
            info = tarfile.TarInfo("./" + path)
            info.size = len(contents)
            t.addfile(info, io.BytesIO(contents))
        for path, target in links.items():
            info = tarfile.TarInfo("./" + path)
            info.type = tarfile.SYMTYPE
            info.linkname = target
            t.addfile(info)
    out = b"!<arch>\n"
    for member, body in (("debian-binary", b"2.0\n"), ("data.tar.xz", data.getvalue())):
        out += f"{member:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(body):<10}`\n".encode() + body
        if len(body) % 2:  # (cada miembro de largo par)
            out += b"\n"
    return out


@pytest.fixture
def bundle(tmp_path):
    """tools/bundle-appimage.py, with a fake package of libxcb-cursor in place of the download."""
    module = load(ROOT / "tools" / "bundle-appimage.py", "bundle_x11")
    lib = "usr/lib/x86_64-linux-gnu/"
    deb = fake_deb({lib + "libxcb-cursor.so.0.0.0": b"ELF cursor",
                    "usr/share/doc/libxcb-cursor0/copyright": b"MIT notice",
                    "usr/share/doc/libxcb-cursor0/README": b"text"},
                   {lib + "libxcb-cursor.so.0": "libxcb-cursor.so.0.0.0"})
    path = tmp_path / "libxcb-cursor0_0.1_amd64.deb"
    path.write_bytes(deb)
    module.download = lambda url, where: path  # (nada se descarga)
    module.fake = (deb, path)
    return module


def test_libraries_under_their_soname(bundle, tmp_path):
    deb, _ = bundle.fake
    bundle.X11_DEBS = (("pool/x/libxcb-cursor0_0.1_amd64.deb", hashlib.sha256(deb).hexdigest()),)
    out = tmp_path / "libs"
    bundle.x11_libs(out)
    # el enlace se sigue; ni el .so.0.0.0 ni el resto del paquete, salvo su aviso de copyright
    assert sorted(p.name for p in out.iterdir()) == ["copyright", "libxcb-cursor.so.0"]
    assert (out / "libxcb-cursor.so.0").read_bytes() == b"ELF cursor"
    assert (out / "copyright" / "libxcb-cursor0").read_bytes() == b"MIT notice"


def test_a_wrong_sum_stops(bundle, tmp_path):
    _, path = bundle.fake
    bundle.X11_DEBS = (("pool/x/libxcb-cursor0_0.1_amd64.deb", "0" * 64),)
    with pytest.raises(OSError):
        bundle.x11_libs(tmp_path / "libs")
    assert not path.exists()  # (borrado, para bajarlo otra vez)


def test_not_a_package(bundle):
    with pytest.raises(OSError):
        bundle.deb_files(b"not an archive")


def test_the_packages_are_pinned(bundle):
    assert len(bundle.X11_DEBS) == 10
    for path, sha256 in bundle.X11_DEBS:
        assert path.startswith("pool/main/"), path
        assert len(sha256) == 64 and int(sha256, 16) >= 0
    assert bundle.X11_HOOK.is_file()


def test_the_hook_goes_after_sitecustomize(bundle, tmp_path):
    """The hook is added at the end of the Python's own sitecustomize.py, which stays."""
    bundle.x11_libs = lambda folder: folder.mkdir(parents=True)  # (sin paquetes)
    site = tmp_path / "site-packages"
    site.mkdir()
    (site / "sitecustomize.py").write_text("OLD = 1\n")
    bundle.add_x11_libs(tmp_path / "AppDir", site)
    text = (site / "sitecustomize.py").read_text()
    assert text.startswith("OLD = 1\n") and "def _py_metronome_x11_libs(" in text
    compile(text, "sitecustomize.py", "exec")
    assert (tmp_path / "AppDir" / bundle.X11_FOLDER).is_dir()


@pytest.mark.skipif(shutil.which("bash") is None or os.name == "nt", reason="AppRun is bash, for Linux")
def test_apprun_points_to_them(bundle, tmp_path):
    """AppRun gives the folder of the libraries in $PY_METRONOME_X11_LIBS, when it is there."""
    fake = tmp_path / "python"
    fake.write_text('#!/bin/bash\necho "${PY_METRONOME_X11_LIBS:-none}"\n')
    fake.chmod(0o755)
    apprun = tmp_path / "AppRun"
    apprun.write_text(bundle.APPRUN % {"python": "python", "x11": bundle.X11_FOLDER})
    apprun.chmod(0o755)
    run = lambda: subprocess.run([str(apprun)], capture_output=True, text=True, check=True,  # noqa: E731
                                 env={"PATH": "/usr/bin:/bin"}).stdout.strip()
    assert run() == "none"
    (tmp_path / bundle.X11_FOLDER).mkdir(parents=True)
    assert run() == str(tmp_path / bundle.X11_FOLDER)


def test_nothing_without_the_folder(monkeypatch):
    monkeypatch.delenv("PY_METRONOME_X11_LIBS", raising=False)
    hook = load(HOOK, "x11_hook")
    assert hook._py_metronome_x11_libs() == []
    assert hook._py_metronome_x11_libs("/no/such/folder") == []


@pytest.mark.skipif(not ctypes.util.find_library("xkbcommon-x11"), reason="this system lacks the X11 libraries")
def test_the_system_ones_first(tmp_path):
    """With the system's libraries there, the copies (empty files here, which would fail) are not used."""
    hook = load(HOOK, "x11_hook_system")
    for name in ("libxcb-cursor.so.0", "libxkbcommon.so.0", "libxkbcommon-x11.so.0"):
        (tmp_path / name).write_bytes(b"")
    assert hook._py_metronome_x11_libs(str(tmp_path)) == []
