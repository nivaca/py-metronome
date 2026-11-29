# Cambios

Los cambios de cada versión de py-metronome.

## 0.1.0 — 2026-11-29

La primera versión.

- Un metrónomo de 20 a 300 BPM, con 1 a 16 pulsos por compás, el primero
  acentuado o no, y subdivisiones del pulso (corcheas, tresillos,
  semicorcheas).
- Cuatro sonidos (madera, caja china, pitido, clic), un volumen con
  refuerzo (de ×1,2 a ×3), y el tempo marcado a golpes con el pulso.
- Un péndulo en la ventana y en la terminal, que llega a un lado en cada
  pulso que se oye.
- Cada golpe en su muestra exacta, sin deriva; cada cambio se oye desde el
  golpe siguiente.
- Una ventana (PySide6), la terminal a pantalla completa (curses) y la
  línea de órdenes, que puede además escribir los golpes en un archivo WAV.
- Un ruido muy débil entre los golpes, para que los auriculares Bluetooth
  no se los traguen.
- En español y en inglés, con un manual de usuario en cada idioma (PDF).
