Software libre que usa py-metronome
==================================

*(English: [THIRD-PARTY.md](THIRD-PARTY.md))*

py-metronome es software libre, bajo la Licencia Pública General de GNU,
versión 3 o posterior (GPL-3.0-or-later). Está construido sobre el software
libre de esta lista. Las versiones son las de py-metronome 0.1.0 (tal como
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
| [LuaLaTeX](https://www.luatex.org), [latexmk](https://ctan.org/pkg/latexmk), makeindex | GPL-2.0-or-later, GPL-2.0-only, MIT | Los manuales de usuario |
| [Junicode](https://github.com/psb1558/Junicode-font), [DejaVu](https://dejavu-fonts.github.io) | OFL-1.1, Bitstream-Vera | Las fuentes de los manuales |


Lo que tomó de otros programas
------------------------------

py-metronome toma algunas partes de dos programas anteriores del mismo
autor, Nicolas Vaughan, ambos bajo la GPL 3 o posterior:

| Programa | Qué se tomó |
|---|---|
| [py-slowdown](https://github.com/nivaca/py-slowdown) | El golpe de madera de su cuenta previa (una nota y su octava que se apagan en pocos milisegundos), la medida del tempo marcado a golpes (la mediana de los últimos intervalos), el ruido débil que mantiene despiertos los auriculares Bluetooth y el tamaño del búfer de salida. Código copiado y adaptado. |
| [py-tuner](https://github.com/nivaca/py-tuner) | La traducción de la interfaz (`interface.py` y el archivo XML de cada idioma), la manera de guardar la configuración, las opciones comunes a las tres interfaces, las cifras grandes de la terminal, la ayuda de las teclas el que corre las pruebas en paralelo (`tools/test.py`) y las herramientas que hacen las imágenes de los manuales (`tools/manual_images.py`, `tools/terminal_images.py`), con el preámbulo y la disposición de los manuales mismos. Código copiado y adaptado. |

Los nombres italianos del tempo y sus márgenes son los de siempre en la
enseñanza de la música; para ellos no se usó ningún programa. Tampoco para
el sonido de caja china: sus tres modos inarmónicos y sus caídas se
fijaron para este programa.
