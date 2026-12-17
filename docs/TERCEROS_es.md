Software libre que usa py-metronome
==================================

*(English: [THIRD-PARTY.md](THIRD-PARTY.md))*

py-metronome es software libre, bajo la Licencia Pública General de GNU,
versión 3 o posterior (GPL-3.0-or-later). Está construido sobre el software
libre de esta lista. Las versiones son las de py-metronome 0.1.4 (tal como
las resuelve `uv.lock`); `uv tree` muestra las de cualquier versión
posterior. Las licencias van como identificadores SPDX, tal como cada
proyecto las declara.

Todas estas licencias permiten usarlos en un programa bajo la GPL 3.
PySide6 y Qt se usan bajo la LGPL 3 de GNU, como bibliotecas que se cargan
al correr.


Las bibliotecas que py-metronome necesita
-----------------------------------------

| Software | Versión | Licencia | Para qué la usa py-metronome |
|---|---|---|---|
| [sounddevice](https://github.com/spatialaudio/python-sounddevice) | 0.5.6 | MIT | Lleva los golpes a la tarjeta de sonido |
| [PortAudio](https://www.portaudio.com/) | 19.7 | MIT | La tarjeta de sonido, debajo de sounddevice |
| [PySide6](https://pyside.org) y Shiboken6 (con Qt 6) | 6.12 | LGPL-3.0-only (o GPL-2.0-only o GPL-3.0-only) | La ventana |
| [NumPy](https://numpy.org) | 2.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | Los sonidos y la pista de golpes |
| Las bibliotecas de X11 que Qt 6.5 y posteriores necesitan y que muchos sistemas no traen: libxcb-cursor, libxcb-icccm, libxcb-image, libxcb-keysyms, libxcb-render-util y libxcb-util ([xcb-util](https://gitlab.freedesktop.org/xorg/lib), de la X.Org Foundation y otros), libxcb-xkb ([libxcb](https://gitlab.freedesktop.org/xorg/lib/libxcb)), libxkbcommon y libxkbcommon-x11 ([libxkbcommon](https://xkbcommon.org/), de Daniel Stone, Ran Benita y otros) | Debian 10 | MIT y X11 (los archivos de empaquetado de Debian: GPL-2.0-or-later) | Solo en la AppImage y en el instalador para Linux: las bibliotecas compiladas de [Debian 10](https://archive.debian.org/debian/) (libxcb-util.so.1, de Debian 11), copiadas sin cambios en `opt/x11-libs/` con el aviso de copyright de cada paquete, y cargadas solo si el sistema no las tiene (`packaging/appimage/x11_libs.py`), para que la ventana se abra allí |
| [Python](https://www.python.org), con su módulo `curses` y [ncurses](https://invisible-island.net/ncurses/) | 3.14 | PSF-2.0 (ncurses: X11) | El lenguaje; la interfaz de terminal |

Lo que estas traen consigo:

| Software | Versión | Licencia |
|---|---|---|
| [cffi](https://github.com/python-cffi/cffi) | 2.1 | MIT-0 |
| [pycparser](https://github.com/eliben/pycparser) | 3.12 | BSD-3-Clause |


Las herramientas con que se construye y se prueba
-------------------------------------------------

| Software | Licencia | Para qué se usa |
|---|---|---|
| [uv](https://github.com/astral-sh/uv) (y uv_build) | MIT OR Apache-2.0 | El entorno, la construcción del paquete |
| [pytest](https://pytest.org) | MIT | Las pruebas |
| [pyte](https://github.com/selectel/pyte) | LGPL-3.0 | Lee la pantalla de la interfaz de terminal para sus imágenes (`tools/terminal_images.py`) |
| [zig](https://ziglang.org) (el paquete ziglang de PyPI) | MIT | Compila PortAudio para la AppImage y el paquete de Debian (`tools/build-libs.py`) |
| [python-appimage](https://github.com/niess/python-appimage) | GPL-3.0 (su Python: PSF-2.0) | El Python de la AppImage, del paquete de Debian y del instalador para Linux |
| [appimagetool](https://github.com/AppImage/appimagetool) | MIT | Hace la AppImage |
| [python-build-standalone](https://github.com/astral-sh/python-build-standalone) | MPL-2.0 (su Python: PSF-2.0) | El Python de los instaladores para Windows y macOS |
| [Inno Setup](https://jrsoftware.org/isinfo.php) | Inno Setup License (estilo BSD) | Hace el instalador para Windows |
| [rpm-build](https://rpm.org), rpm-sign, rpmdevtools | GPL-2.0-or-later | El RPM |
| [GnuPG](https://gnupg.org) | GPL-3.0-or-later | Firma los archivos, el RPM y la etiqueta |
| [Inkscape](https://inkscape.org) | GPL-2.0-or-later | Dibuja los íconos a partir de su SVG |
| [Pillow](https://python-pillow.org) | MIT-CMU | El ícono para Windows (.ico) |
| [AppStream](https://www.freedesktop.org/wiki/Distributions/AppStream/), desktop-file-utils | LGPL-2.1-or-later, GPL-2.0-or-later | Comprueban los metadatos y la entrada del menú |
| [LuaLaTeX](https://www.luatex.org), [latexmk](https://ctan.org/pkg/latexmk), makeindex | GPL-2.0-or-later, GPL-2.0-only, MIT | Los manuales de usuario |
| [Junicode](https://github.com/psb1558/Junicode-font), [DejaVu](https://dejavu-fonts.github.io) | OFL-1.1, Bitstream-Vera | Las fuentes de los manuales |


Lo que tomó de otros programas
------------------------------

py-metronome toma algunas partes de dos programas anteriores del mismo
autor, Nicolas Vaughan, ambos bajo la GPL 3 o posterior:

| Programa | Qué se tomó |
|---|---|
| [py-slowdown](https://github.com/nivaca/py-slowdown) | El golpe de madera de su cuenta previa (una nota y su octava que se apagan en pocos milisegundos), la medida del tempo marcado a golpes (la mediana de los últimos intervalos), el ruido débil que mantiene despiertos los auriculares Bluetooth, el tamaño del búfer de salida, el refuerzo del volumen (sus factores y su aviso en rojo; escrito de nuevo), y toda la publicación: las herramientas que la hacen, la firman y la publican (`tools/release.py`, `sign_release.py`, `zenodo.py`, `bundle-deb.py`, `bundle-run.py`, `bundle-installer.py`, `icons.py`), los instaladores para Windows y macOS y los flujos que los hacen en GitHub. Código copiado y adaptado. |
| [py-tuner](https://github.com/nivaca/py-tuner) | La traducción de la interfaz (`interface.py` y el archivo XML de cada idioma), la manera de guardar la configuración, las opciones comunes a las tres interfaces, las cifras grandes de la terminal, la ayuda de las teclas, el que corre las pruebas en paralelo (`tools/test.py`) y las herramientas que hacen las imágenes de los manuales (`tools/manual_images.py`, `tools/terminal_images.py`), con el preámbulo y la disposición de los manuales mismos; y el empaquetado para Linux: el spec del RPM y `packaging/build-rpm.sh`, la AppImage (`tools/bundle-appimage.py`, con el PortAudio de `tools/build-libs.py`) y las páginas de manual hechas con la ayuda (`tools/manpage.py`). Código copiado y adaptado. |

Los nombres italianos del tempo y sus márgenes son los de siempre en la
enseñanza de la música; para ellos no se usó ningún programa. Tampoco para
el sonido de caja china: sus tres modos inarmónicos y sus caídas se
fijaron para este programa.
