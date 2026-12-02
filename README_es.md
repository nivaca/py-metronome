py-metronome
============

*Read in English: [README.md](README.md).*

Un metrónomo con acentos, subdivisiones y tempo marcado a golpes. Funciona
en una ventana, en la terminal a pantalla completa o como una sola línea en
la línea de comandos, en español o en inglés, y puede también escribir sus
golpes en un archivo WAV.

Cada golpe cae en su muestra exacta: la posición del siguiente se lleva en
muestras con decimales, para que ningún error de redondeo se acumule, a
cualquier tempo y pida la tarjeta de sonido sus bloques como los pida. Tras
dos mil pulsos a 113 BPM, el último golpe sigue en la muestra que le toca.


Qué hace
--------

- Tempo de 20 a 300 BPM, de uno en uno o de diez en diez, con una barra, o
  marcado a golpes con el pulso unas cuantas veces. Al lado se ve su
  nombre italiano (Largo, Andante, Allegro...).
- De 1 a 16 pulsos por compás, con el primero acentuado (más agudo y más
  fuerte) o sin acento.
- Subdivisiones del pulso: corcheas, tresillos o semicorcheas, con un
  golpe propio, más suave.
- Siete sonidos: madera, caja china, cencerro, claves, hi-hat, pitido y
  clic.
- Un refuerzo del volumen, para tocar junto a un instrumento fuerte: los
  golpes más fuertes por un factor de ×1,2 a ×3 (×1,8 si no se cambia), y
  el volumen conserva su número. Donde los golpes más fuertes se recortan,
  el volumen se pone en rojo.
- Cada cambio se oye desde el golpe siguiente, sin parar; un tempo nuevo
  cuenta desde el último golpe.
- El pulso se muestra cuando se oye: se tiene en cuenta el retardo de la
  tarjeta de sonido.
- Una animación que llega con cada pulso, en la ventana y en la terminal:
  un péndulo (con la pesa arriba para un tempo lento y abajo para uno
  rápido), una pelota que salta de pulso en pulso, un marcador que barre,
  un anillo que se llena a lo largo del compás, un destello en cada pulso o
  el gesto de un director; o ninguna. La ventana y la terminal guardan una cada una.
- Un ruido muy débil entre los golpes mantiene despiertos los auriculares
  Bluetooth, que si no se apagan y se tragan los primeros golpes (se puede
  quitar).
- `py-metronome cli --wav golpes.wav` escribe los golpes en un archivo en
  lugar de tocarlos.


Instalación
-----------

Las versiones están en [GitHub](https://github.com/nivaca/py-metronome/releases)
y en [Codeberg](https://codeberg.org/nivaca/py-metronome/releases), con
paquetes para Linux, el wheel y el código fuente. Sus instaladores traen
todo lo que el programa necesita (su propio Python, Qt y PortAudio), así
que no hay que instalar nada más.

Los instaladores para Windows y macOS no se publican: quien quiera uno lo
hace desde el código fuente, en ese sistema, con el mismo script que uso
yo (necesita [uv](https://docs.astral.sh/uv/); en Windows, además, [Inno
Setup](https://jrsoftware.org/isinfo.php); en macOS, nada más):

    uv run python tools/bundle-installer.py --system windows
    uv run python tools/bundle-installer.py --system macos   # (--arch arm64 o x86_64; por omisión, el de ese Mac)

El instalador queda en `build/installers/`, sin firma mía. Si no, el
programa corre [desde el código
fuente](#cómo-correrlo-desde-el-código-fuente) en los dos sistemas.

- **Windows** 10 o posterior: `py-metronome-VERSIÓN-windows-x64-setup.exe`.
  Instala para usted solo, sin permisos de administrador (o para todos, si
  así lo elige), con una entrada en el menú Inicio, y pone `py-metronome`
  en el PATH, para la terminal y la línea de comandos. Microsoft no firma el
  instalador: si SmartScreen lo detiene, elija *Más información > Ejecutar
  de todas formas*.
- **macOS** 14 o posterior: `py-metronome-VERSIÓN-macos-arm64.dmg` (Apple
  Silicon) o `-macos-x86_64.dmg` (Intel). Arrastre py-metronome a
  Aplicaciones. Apple no lo ha notarizado: la primera vez, elija *Abrir de
  todos modos* en Ajustes del Sistema > Privacidad y seguridad. La terminal
  y la línea de comandos son
  `/Applications/py-metronome.app/Contents/MacOS/py-metronome tui` (o
  `cli`).
- **Linux**: un RPM para Fedora (también en Copr: `sudo dnf copr enable
  nivaca/py-metronome` y `sudo dnf install py-metronome`), que usa la
  PortAudio y el PySide6 de Fedora; un paquete de Debian para Debian 12,
  Ubuntu 22.04 y posteriores (también en el repositorio APT de mis
  programas, [github.com/nivaca/apt](https://github.com/nivaca/apt), para
  que `apt upgrade` traiga cada versión nueva); y, para cualquier Linux con
  glibc 2.34 o posterior, un instalador (`sh
  py-metronome-VERSIÓN-linux-x86_64.run`, para usted solo, o con sudo para
  todos, con una entrada en el menú y un desinstalador) y una AppImage, que
  no necesita instalación.
- El wheel y el código fuente, para instalarlo con pip.

Cada archivo va firmado con la clave de `packaging/RPM-GPG-KEY-py-metronome`
(`ARCHIVO.asc`, y `SHA256SUMS` con su firma): `gpg
--import RPM-GPG-KEY-py-metronome` y luego `gpg --verify ARCHIVO.asc
ARCHIVO`.


En Android
----------

[py-metronome para Android](https://github.com/nivaca/py-metronome-android)
(también en [Codeberg](https://codeberg.org/nivaca/py-metronome-android)) es
este metrónomo para el teléfono: los mismos golpes, sonidos, tempo marcado y
animaciones, escritos de nuevo en Kotlin, con la misma configuración, que
puede copiarse de uno a otro (en el teléfono, Ajustes > Copiar la
configuración e Importar la configuración); sigue sonando con la pantalla
apagada, con una notificación para pararlo. Pide Android 10 o posterior, y
solo el permiso de mostrar esa notificación. Su APK firmado está en sus publicaciones, y también en mi
repositorio de F-Droid, `https://nivaca.codeberg.page/fdroid/repo`, y se
puede seguir con Obtainium. La terminal, la línea de comandos y la elección
de la tarjeta de sonido solo están aquí.


Cómo correrlo desde el código fuente
------------------------------------

Desde el código fuente, py-metronome necesita Python 3.14 o posterior y la
PortAudio del sistema (`sudo dnf install portaudio`, `sudo apt install
libportaudio2`). Con [uv](https://docs.astral.sh/uv/):

    uv run py-metronome                  # la ventana
    uv run py-metronome tui              # la terminal a pantalla completa
    uv run py-metronome cli 90           # una línea de texto, a 90 BPM
    uv run py-metronome cli --bars 4     # cuatro compases, y para
    uv run py-metronome cli --wav golpes.wav --bars 16 --bpm 100 -s 2
    uv run py-metronome devices          # las salidas
    uv run py-metronome --help

Las opciones son las mismas en los tres modos: `--bpm` (o el número tras
el modo), `--beats`, `--subdivision` (de 1 a 4), `--accent` y
`--no-accent`, `--sound`, `--volume` (de 0 a 100), `--boost` y
`--boost-factor`, `--animation`, `--no-dots`, `--device`,
`--no-keep-awake` y `--language`. Cambian la configuración solo por esta
vez, salvo que se dé `--save`.


La ventana
----------

![La ventana](docs/img/gui_es.png)

El tempo se cambia con la barra, con los botones − y + o con la casilla, y
con las teclas cuando ninguna casilla tiene el foco: ← y → de uno en uno,
Av Pág y Re Pág de diez en diez. ↓ y ↑ cambian el volumen en una décima,
y *Refuerzo* (o la V) hace más fuertes los golpes. La barra espaciadora
empieza y para. Las letras valen esté donde esté el foco: la T marca el
tempo, la P elige la siguiente animación (*Metrónomo → Animación*: el
péndulo, la pelota que rebota, el barrido, o ninguna) y la D muestra u
oculta los círculos de los pulsos (*Metrónomo → Mostrar los pulsos*). El
dispositivo de salida, el ruido
para los auriculares, cuánto multiplica los golpes el *Refuerzo* y el
idioma están en *Metrónomo → Ajustes*.


La terminal
-----------

    py-metronome tui

Empieza a sonar en el acto (`--paused` espera la barra espaciadora). Las
teclas:

| Tecla | Qué hace |
|---|---|
| Espacio | Empezar o parar |
| ← / → | 1 BPM más lento / más rápido |
| AvPág / RePág | 10 BPM más lento / más rápido |
| ↓ / ↑ | Más suave / más fuerte |
| t | Marcar el tempo (unos cuantos golpes) |
| b / B | Un pulso más / menos en el compás |
| s | La siguiente subdivisión: ninguna, corcheas, tresillos, semicorcheas |
| a | Acentuar el primer pulso, o no |
| k | El siguiente sonido: madera, caja china, cencerro, claves, hi-hat, pitido, clic |
| + / - | Más fuerte / más suave, como ↑ / ↓ |
| v | El refuerzo del volumen, encendido o apagado |
| p | La siguiente animación: péndulo, pelota, barrido, progreso, destello, director, ninguna |
| d | Mostrar u ocultar las marcas de los pulsos |
| l | El siguiente idioma de la interfaz |
| q | Salir |


La línea de comandos
-------------------

En una terminal, el compás y el pulso que suena se reescriben en una línea
con el tempo y el volumen (`compás   12   ○ ● ○ ○   120 BPM   80 %`), y las
mismas teclas los cambian mientras suena: ← y → el tempo de uno en uno, Av
Pág y Re Pág de diez en diez, ↓ y ↑ el volumen, v el refuerzo, d los
puntos; q termina. Esos cambios
valen solo por esa vez. En una tubería sale una línea por pulso (`12.2`).
Suena hasta Ctrl+C, o durante los compases de `--bars`. Con
`--wav ARCHIVO` no suena nada: los golpes de `--bars` compases (ocho, si no
se dice) se escriben en ARCHIVO, un WAV monofónico de 16 bits que empieza
en el primer golpe.


Configuración
-------------

La ventana y la terminal guardan cada cambio en el acto, en
`~/.config/py-metronome/settings.json` (bajo `$XDG_CONFIG_HOME`, si está
definida). Un valor que falte o no sirva en ese archivo vuelve al de
fábrica, sin error.


Pruebas
-------

    uv run python tools/test.py

corre cada archivo de pruebas en un proceso propio, tantos a la vez como
procesadores haya (`uv run pytest` los corre uno tras otro). Cómo se
publica una versión lo cuenta [packaging/RELEASING.md](packaging/RELEASING.md)
(en inglés).


Documentación
-------------

- El manual de usuario: [docs/MANUAL_es.pdf](docs/MANUAL_es.pdf) (en inglés,
  [docs/MANUAL_en.pdf](docs/MANUAL_en.pdf)); `man py-metronome` una vez
  instalado el RPM o el paquete de Debian.
- [La descripción de py-metronome](docs/DESCRIPCI%C3%93N_es.md), y la
  historia de cómo se hizo, en inglés, [DESCRIPTION.md](docs/DESCRIPTION.md).
- [El software libre que usa](docs/TERCEROS_es.md).
- [Los cambios de cada versión](CHANGELOG_es.md).


Licencia
--------

py-metronome es software libre, bajo la Licencia Pública General de GNU,
versión 3 o posterior (GPL-3.0-or-later); véase [LICENSE](LICENSE).

Nicolas Vaughan <nicolasvaughan@proton.me>
