# py-metronome 0.1.4: descripción

## Análisis

py-metronome es un metrónomo. Da golpes regulares a un tempo de 20 a 300 pulsos por minuto, con compases de 1 a 16 pulsos, el primero acentuado o no, y puede subdividir cada pulso en corcheas, tresillos o semicorcheas. El tempo se cambia de uno en uno o de diez en diez, con una barra, o marcándolo a golpes. Funciona en una ventana, en la terminal a pantalla completa y en la línea de comandos, donde además puede escribir los golpes en un archivo WAV en lugar de tocarlos.

El requisito central era la regularidad: un metrónomo que se atrasa o que titubea no sirve para estudiar. Cada golpe debía caer en su muestra exacta, a cualquier tempo y durante cualquier tiempo, y los cambios (de tempo, de compás, de sonido) debían oírse sin parar la música. El pulso que muestra la pantalla debía ser el que se oye, no el que se calculó una décima de segundo antes.

Los demás requisitos los fijó el autor, a partir de dos programas suyos anteriores. De py-slowdown, un reproductor que ralentiza grabaciones, venían la cuenta previa con su golpe de madera, el tempo marcado a golpes y el problema de los auriculares Bluetooth, que se apagan en el silencio y se tragan los primeros golpes. De py-tuner, un afinador, venía la idea de las tres interfaces, con las mismas opciones. Como los demás programas del autor, debía hablar español e inglés y requerir Python 3.14.

## Diseño

El programa se divide en capas que solo conocen las de abajo. `tempo.py` tiene los límites del tempo, sus nombres italianos y la clase `TapTempo`. `sounds.py` hace los siete sonidos (madera, caja china, cencerro, claves, hi-hat, pitido y clic), cada uno en tres variantes: el acento, el pulso y la subdivisión. `settings.py` guarda la configuración, la misma para las tres interfaces. `engine.py` es el motor: la clase `Clicker` hace la pista de golpes bloque a bloque, sin saber nada de la tarjeta de sonido, y la clase `Metronome` la lleva a la salida y dice qué golpe se oye en cada momento. `interface.py` traduce los textos con `tr()`, que los busca en `locale/es.xml`. Encima están `cli.py`, `tui.py` y el paquete `gui`, más `display.py`, con lo que las tres muestran igual, y `app.py`, que lee las opciones.

La decisión principal fue no tocar los golpes uno por uno, con esperas entre ellos, sino hacer una pista continua de muestras que la tarjeta de sonido pide por bloques desde su propio hilo. Así el reloj es el de la tarjeta y no el del sistema operativo, que puede despertar tarde al programa. La otra fue separar la pista de la salida: `Clicker` se prueba entero sin tarjeta de sonido, y las interfaces reciben el metrónomo como un parámetro, de modo que las pruebas les dan uno falso que usa el reloj como tarjeta.

### Las mismas teclas en las tres interfaces

← y → cambian el tempo, ↓ y ↑ el volumen, Av Pág y Re Pág el tempo de diez en diez; una sola función, `display.step`, dice qué hace cada tecla. La línea de comandos las lee solo si su entrada y su salida son una terminal, en modo cbreak (sin eco, con Ctrl+C vivo), y sus cambios no se guardan.

## Implementación

Está escrito en Python 3.14, con NumPy para los sonidos y la pista, sounddevice (y PortAudio) para la tarjeta de sonido, PySide6 para la ventana y curses, de la biblioteca estándar, para la terminal. Tiene 42 archivos de Python, unas 8800 líneas, de las cuales unas 2400 son pruebas y unas 3550 son las herramientas de la publicación, y dos manuales de usuario en LaTeX.

### Los golpes, sin deriva

`Clicker` lleva la posición del próximo golpe en muestras, con decimales, y le suma el período después de cada golpe; el golpe empieza en esa posición redondeada. Si se redondeara el período (a 113 BPM y 44 100 muestras por segundo son 23 415,929… muestras), el error se acumularía. Cada golpe dura 60 milisegundos y puede empezar al final de un bloque y acabar en el siguiente: se guarda la lista de los sonidos que siguen sonando, cada uno con la muestra donde empezó, y a cada bloque se suma la parte que le toca.

### Los cambios mientras suena

Un tempo nuevo cuenta desde el último golpe: el siguiente llega un período nuevo después, o en el acto si ese momento ya pasó. El contador de pulsos y subdivisiones se devuelve a su margen antes de cada golpe, de modo que un compás que se acorta termina enseguida. Con un límite de compases, el primer golpe que lo pasaría no suena, y su posición marca el final.

### El pulso que se oye

En cada bloque, PortAudio dice cuándo llegará su primera muestra al altavoz. El programa guarda ese instante con el número de la muestra y, de ahí, calcula qué muestra suena en cualquier momento, y por tanto qué golpe. Si el sistema da un retardo absurdo, se usa la latencia de la salida.

### Lo que viene de py-slowdown y py-tuner

De py-slowdown vienen el golpe de madera (un seno con un tercio de su octava, que se apaga en unos quince milisegundos), la mediana de los intervalos del tempo marcado y el ruido muy débil, a unos −62 dBFS, que mantiene despiertos los auriculares Bluetooth. De py-tuner vienen `interface.py`, la configuración, las opciones comunes, las cifras grandes de la terminal y `tools/test.py`. En la ventana, la barra espaciadora y las flechas se atienden solo cuando ningún control las toma; como atajos de la ventana entera les quitaban las teclas a las casillas.

### La caja china

El golpe de madera es una nota con su octava, y por eso se oye como nota. La caja china imita el bloque de madera hueco: tres modos inarmónicos, a 1, 2,43 y 3,87 veces el más grave, que se apagan en 18, 9 y 5 milisegundos, sobre dos milisegundos de ruido por el golpe de la baqueta. El modo grave está en 800 Hz para el pulso, 1050 para el acento y 620 para la subdivisión.

### El refuerzo del volumen

Como en py-slowdown, una casilla, Refuerzo, junto al volumen, multiplica los golpes por un factor de los ajustes (×1,2 a ×3; 1,8 si no se cambia), y el volumen conserva su número; en la terminal y en la línea de comandos lo cambia la v. Lo que pasa del máximo se recorta. Como el programa hace sus propios sonidos, sabe cuándo pasa eso: el acento se recorta cuando el volumen por el factor pasa de 1, y desde ahí el número del volumen se pone en rojo.

### Las animaciones

`Metronome.position` da el último golpe oído y cuánto ha pasado de su pulso. Con eso, el péndulo llega a un lado en cada pulso siguiendo un coseno (`display.Swing`), la pelota salta de pulso en pulso por una parábola (`display.hop`) y el barrido va de extremo a extremo; además, un anillo del compás, un destello y el gesto de un director. En la terminal se mueven por medias celdas o puntos braille. La ventana y la terminal guardan cada una su animación; las marcas de los pulsos pueden ocultarse. Las letras de la ventana son atajos: antes, algunas cajas se las quedaban.

## Validación

Hay 210 pruebas, en trece archivos, que `tools/test.py` corre en paralelo, cada archivo en un proceso propio, en unos tres segundos. Comprueban la posición de cada golpe durante dos mil pulsos a cuatro tempos y dos frecuencias de muestreo; que la pista sea idéntica, muestra por muestra, con bloques de cualquier tamaño; el contador de compases, pulsos y subdivisiones; los cambios de tempo, compás, sonido y volumen mientras suena; el límite de compases; el refuerzo del volumen y dónde recorta los golpes; el ruido para los auriculares y sus niveles; el archivo WAV, qué golpe se oye en un momento dado y cuánto ha pasado de su pulso, con una tarjeta de sonido falsa. Una prueba abre la tarjeta de verdad, si la hay, y toca un compás a volumen cero.

Otras comprueban la forma, el nivel y la altura de los sonidos, el tempo marcado a golpes, la configuración y su archivo, las opciones de la línea de comandos y sus errores, la salida de la línea de comandos en una terminal y en una tubería, el vaivén del péndulo y el salto de la pelota de pulso en pulso, su dibujo y el del barrido en la terminal, cada animación en una pseudoterminal, las letras de la ventana con el foco en cada control, la interfaz de terminal entera en una pseudoterminal, la ventana fuera de la pantalla (sus controles, sus teclas, los pulsos que muestra mientras suena), la traducción al español, la forma de esta documentación y los manuales (su versión, sus imágenes, sus teclas y sus sonidos). Otras comprueban el empaquetado (que las versiones coincidan en todos los archivos, que el spec, la entrada del menú y los metadatos sean válidos, que la clave fijada sea la que se publica, que las páginas de manual estén al día), la firma de una versión con una clave desechable y el depósito para Zenodo. El RPM, la AppImage, el paquete de Debian y el instalador para Linux se hicieron aquí, y la AppImage y el instalador se corrieron. Además, el programa se corrió con la tarjeta de sonido desde la línea de comandos, y la ventana y la terminal se revisaron a ojo, en los dos idiomas; las teclas de la línea de comandos se probaron en una pseudoterminal con la tarjeta de verdad.

## Plataforma

Fue desarrollado y probado en Fedora Linux 45. Necesita Python 3.14 o posterior, NumPy, sounddevice con la biblioteca PortAudio del sistema y, para la ventana, PySide6; la terminal y la línea de comandos no cargan Qt. Funciona en Linux, Windows 10 o posterior (donde el paquete windows-curses da curses a la terminal) y macOS 14 o posterior; las tres interfaces se probaron en Linux, y los instaladores para Windows y macOS, que no se publican, se prueban en GitHub Actions, que los hace, los instala, los corre y los quita. Los instaladores y la AppImage traen su propio Python, Qt y PortAudio. Desde la 0.1.4 la AppImage (y el instalador para Linux, que sale de ella) trae además las bibliotecas de X11 que Qt pide desde la 6.5 y que un Ubuntu 22.04 recién instalado no tiene, y carga cada una solo si el sistema no la tiene. No necesita internet.

## Ambiente

Fue desarrollado en noviembre de 2026, con uv para el entorno y pytest para las pruebas. El código está en GitHub (github.com/nivaca/py-metronome), donde se publican las versiones; cada versión, firmada, trae un RPM (también en Copr: `sudo dnf copr enable nivaca/py-metronome`), un paquete de Debian (también en el repositorio APT github.com/nivaca/apt), un instalador para Linux, una AppImage, el wheel y el código, y se deposita en Zenodo. Desde diciembre de 2026 los instaladores para Windows y macOS ya no se publican: cada vez tardaban una media hora, GitHub a menudo no tenía un Mac libre y la mayoría de las versiones cambiaban poco en esos sistemas. Quien necesite uno lo hace en ese sistema, desde el código, con `uv run python tools/bundle-installer.py --system windows` o `--system macos` (en Windows hace falta además Inno Setup); el instalador queda en `build/installers/`, sin firma del autor. `tools/release.py` la hace (véase `packaging/RELEASING.md`). Los manuales de usuario están en `docs/MANUAL_es.pdf` y `docs/MANUAL_en.pdf`; se compilan con `latexmk` en `docs/`, y sus imágenes las hace `tools/manual_images.py`. Desde el código fuente se corre con `uv run py-metronome` (la ventana), `uv run py-metronome tui` (la terminal) o `uv run py-metronome cli` (la línea de comandos), y las pruebas con `uv run python tools/test.py`. La configuración se guarda en `~/.config/py-metronome/settings.json`, o bajo `$XDG_CONFIG_HOME` si está definida.
