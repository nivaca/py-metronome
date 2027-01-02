# Cambios

Los cambios de cada versión de py-metronome.

## 0.1.5 — 2027-01-01

- La documentación, revisada en español y en inglés: redacción más sucinta, y
  comillas “ ” en español.
- Los README dan la dirección actual del repositorio de F-Droid de
  py-metronome para Android.
- `pyproject.toml` acepta también uv_build 0.14 (`<0.15`, antes `<0.14`):
  Fedora Rawhide tiene uv-build 0.14.0, y un RPM construido allí no tenía
  con qué construirse; 0.14.0 hace la misma rueda y el mismo paquete
  fuente que 0.13.

## 0.1.4 — 2026-12-17

- La AppImage abre su ventana en sistemas sin las bibliotecas de X11 que
  Qt 6.5 y posteriores necesitan (un Ubuntu 22.04 recién instalado no
  tiene `libxcb-cursor`, `libxkbcommon-x11` ni otras, y la AppImage
  terminaba enseguida con "no Qt platform plugin could be initialized"):
  las lleva, de Debian 10, con sus avisos de copyright, y carga cada una
  solo si el sistema no la tiene (`packaging/appimage/x11_libs.py`, al
  final del `sitecustomize.py` de su Python). El instalador para Linux
  (`.run`), hecho de la AppImage, también las lleva.
- El depósito de Zenodo lleva el código de la etiqueta en un `.zip`
  (`py-metronome-VERSIÓN-source.zip`, hecho con `git archive`, con los
  manuales), con su firma, un `SHA256SUMS` firmado y la clave pública; antes
  era un `.tar.gz`. `tools/zenodo.py` sigue aceptando un depósito con
  `.tar.gz`, como los borradores de antes.
- El guion de publicación (`tools/release.py`) pone la etiqueta con
  la primera identidad de la clave de firma como dirección de quien
  etiqueta (`git -c user.email=…`), para que GitHub la muestre como
  verificada.

## 0.1.3 — 2026-12-01

- Las versiones se publican solo en GitHub; el repositorio de Codeberg ya
  no se mantiene al día.
- tools/bundle-appimage.py prueba la AppImage nueva por su ruta completa: la
  prueba corre desde otra carpeta, donde la ruta relativa de `--output` no
  se hallaba.

## 0.1.2 — 2026-12-01

- En español, “línea de comandos” en lugar de “línea de órdenes”, en la
  interfaz y en la documentación.

## 0.1.1 — 2026-11-29

- Un ícono nuevo: un péndulo detenido en un extremo de su vaivén, con un
  fantasma tenue en el otro, y debajo cuatro pulsos, el primero acentuado.
  Se lee mejor que la pirámide en los tamaños pequeños de una barra de
  tareas o de un menú.

## 0.1.0 — 2026-11-29

La primera versión.

- Un metrónomo de 20 a 300 BPM, con 1 a 16 pulsos por compás, el primero
  acentuado o no, y subdivisiones del pulso (corcheas, tresillos,
  semicorcheas).
- Siete sonidos (madera, caja china, cencerro, claves, hi-hat, pitido,
  clic), un volumen con refuerzo (de ×1,2 a ×3), y el tempo marcado a golpes
  con el pulso.
- Una animación que llega con cada pulso que se oye, en la ventana y en la
  terminal (cada una la suya): un péndulo, una pelota que rebota, un
  barrido, el progreso del compás, un destello o el gesto de un director, o
  ninguna. También las marcas de los pulsos pueden ocultarse.
- Cada golpe en su muestra exacta, sin deriva; cada cambio se oye desde el
  golpe siguiente.
- Una ventana (PySide6), la terminal a pantalla completa (curses) y la
  línea de comandos, que puede además escribir los golpes en un archivo WAV.
- Un ruido muy débil entre los golpes, para que los auriculares Bluetooth
  no se los traguen.
- En español y en inglés, con un manual de usuario en cada idioma (PDF) y
  páginas de manual.
- Instaladores para Windows y macOS, un RPM (también en Copr), un paquete
  de Debian (también en el repositorio APT), un instalador para cualquier
  Linux y una AppImage, todos firmados.
