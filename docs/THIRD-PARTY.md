Open-source software used by py-metronome
=========================================

*(Español: [TERCEROS_es.md](TERCEROS_es.md))*

py-metronome is free software, under the GNU General Public License,
version 3 or later (GPL-3.0-or-later). It is built on the open-source
software listed here. The versions are those of py-metronome 0.1.3 (as
`uv.lock` resolves them); `uv tree` shows those of any later version.
Licences are given as SPDX identifiers, as each project declares them.

All of these licences allow their use in a program under the GPL 3.
PySide6 and Qt are used under the GNU LGPL 3, as libraries loaded at run
time.


The libraries py-metronome needs
--------------------------------

| Software | Version | Licence | What py-metronome does with it |
|---|---|---|---|
| [sounddevice](https://github.com/spatialaudio/python-sounddevice) | 0.5.6 | MIT | Takes the clicks to the sound card |
| [PortAudio](https://www.portaudio.com/) | 19.7 | MIT | The sound card, under sounddevice |
| [PySide6](https://pyside.org) and Shiboken6 (with Qt 6) | 6.12 | LGPL-3.0-only (or GPL-2.0-only or GPL-3.0-only) | The window |
| [NumPy](https://numpy.org) | 2.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | The sounds and the click track |
| The X11 libraries that Qt 6.5 and later needs and many systems lack: libxcb-cursor, libxcb-icccm, libxcb-image, libxcb-keysyms, libxcb-render-util and libxcb-util ([xcb-util](https://gitlab.freedesktop.org/xorg/lib), by the X.Org Foundation and others), libxcb-xkb ([libxcb](https://gitlab.freedesktop.org/xorg/lib/libxcb)), libxkbcommon and libxkbcommon-x11 ([libxkbcommon](https://xkbcommon.org/), by Daniel Stone, Ran Benita and others) | Debian 10 | MIT and X11 (Debian's packaging files: GPL-2.0-or-later) | Only in the AppImage and the installer for Linux: the compiled libraries of [Debian 10](https://archive.debian.org/debian/) (libxcb-util.so.1 from Debian 11), copied unchanged into `opt/x11-libs/` with the copyright notice of each package, and loaded only when the system lacks them (`packaging/appimage/x11_libs.py`), so that the window opens there |
| [Python](https://www.python.org), with its `curses` module and [ncurses](https://invisible-island.net/ncurses/) | 3.14 | PSF-2.0 (ncurses: X11) | The language; the terminal interface |

What these bring with them:

| Software | Version | Licence |
|---|---|---|
| [cffi](https://github.com/python-cffi/cffi) | 2.1 | MIT-0 |
| [pycparser](https://github.com/eliben/pycparser) | 3.12 | BSD-3-Clause |


The tools that build and test it
--------------------------------

| Software | Licence | What it is used for |
|---|---|---|
| [uv](https://github.com/astral-sh/uv) (and uv_build) | MIT OR Apache-2.0 | The environment, the build of the package |
| [pytest](https://pytest.org) | MIT | The tests |
| [pyte](https://github.com/selectel/pyte) | LGPL-3.0 | Reads the terminal interface's screen for its pictures (`tools/terminal_images.py`) |
| [zig](https://ziglang.org) (the ziglang package of PyPI) | MIT | Compiles PortAudio for the AppImage and the Debian package (`tools/build-libs.py`) |
| [python-appimage](https://github.com/niess/python-appimage) | GPL-3.0 (its Python: PSF-2.0) | The Python inside the AppImage, the Debian package and the installer for Linux |
| [appimagetool](https://github.com/AppImage/appimagetool) | MIT | Makes the AppImage |
| [python-build-standalone](https://github.com/astral-sh/python-build-standalone) | MPL-2.0 (its Python: PSF-2.0) | The Python of the installers for Windows and macOS |
| [Inno Setup](https://jrsoftware.org/isinfo.php) | Inno Setup License (BSD-style) | Makes the installer for Windows |
| [rpm-build](https://rpm.org), rpm-sign, rpmdevtools | GPL-2.0-or-later | The RPM |
| [GnuPG](https://gnupg.org) | GPL-3.0-or-later | Signs the files, the RPM and the tag |
| [Inkscape](https://inkscape.org) | GPL-2.0-or-later | Draws the icons from their SVG |
| [Pillow](https://python-pillow.org) | MIT-CMU | The icon for Windows (.ico) |
| [AppStream](https://www.freedesktop.org/wiki/Distributions/AppStream/), desktop-file-utils | LGPL-2.1-or-later, GPL-2.0-or-later | Check the metadata and the menu entry |
| [LuaLaTeX](https://www.luatex.org), [latexmk](https://ctan.org/pkg/latexmk), makeindex | GPL-2.0-or-later, GPL-2.0-only, MIT | The user manuals |
| [Junicode](https://github.com/psb1558/Junicode-font), [DejaVu](https://dejavu-fonts.github.io) | OFL-1.1, Bitstream-Vera | The fonts of the manuals |


What it took from other programs
--------------------------------

py-metronome takes some parts from two earlier programs by the same
author, Nicolas Vaughan, both under the GPL 3 or later:

| Program | What was taken |
|---|---|
| [py-slowdown](https://github.com/nivaca/py-slowdown) | The wood click of its count-in (a note and its octave that die in a few milliseconds), the measure of a tapped tempo (the median of the last intervals), the faint noise that keeps Bluetooth headphones awake, the size of the output buffer, the volume boost (its factors and its red warning; written anew), and the whole release: the tools that make, sign and publish it (`tools/release.py`, `sign_release.py`, `zenodo.py`, `bundle-deb.py`, `bundle-run.py`, `bundle-installer.py`, `icons.py`), the installers for Windows and macOS and the workflows that build them on GitHub. Code copied and adapted. |
| [py-tuner](https://github.com/nivaca/py-tuner) | The translation of the interface (`interface.py` and the XML file of each language), the way the settings are kept, the options shared by the three interfaces, the big digits of the terminal, the help of the keys, the runner of the tests in parallel (`tools/test.py`), and the tools that make the pictures of the manuals (`tools/manual_images.py`, `tools/terminal_images.py`), with the preamble and the layout of the manuals themselves; and the packaging for Linux: the RPM's spec and `packaging/build-rpm.sh`, the AppImage (`tools/bundle-appimage.py`, with the PortAudio of `tools/build-libs.py`) and the manual pages made from the help (`tools/manpage.py`). Code copied and adapted. |

The Italian tempo markings and their ranges are the usual ones of music
teaching; no program was used for them. Nor for the woodblock sound: its
three inharmonic modes and their decays were set for this program.
