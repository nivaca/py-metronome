"""La entrada del programa: lee las opciones y arranca la ventana, la terminal o la línea de comandos.

Las opciones comunes (tempo, compás, subdivisión, acento, sonido, volumen,
salida...) valen para los tres modos y pisan la configuración guardada solo
en esta sesión, salvo que se pida --save. (Como en py-tuner.)
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from . import __version__, engine, interface, sounds, tempo
from . import settings as settings_mod
from .interface import tr
from .settings import Settings

# La descripción y el epílogo de --help, en inglés (las claves de su traducción)
DESCRIPTION = ("A metronome with accents, subdivisions and tap tempo, in a window, in the terminal or on the "
               "command line.")
EPILOG = ("Without a command, the window opens. Options given here override the saved settings for this "
          "session only, unless --save is given. Settings: {path}")

MODES = ("gui", "tui", "cli", "devices")


def shown_path(path: Path) -> str:
    """PATH with the home folder written ~, as a help reads it."""
    try:
        return "~/" + str(path.relative_to(Path.home()))
    except ValueError:
        return str(path)


def parser() -> argparse.ArgumentParser:
    """Las opciones de la línea de comandos, en el idioma de la interfaz."""
    p = argparse.ArgumentParser(prog="py-metronome", description=tr(DESCRIPTION),
                                epilog=tr(EPILOG, path=shown_path(settings_mod.path())), add_help=False)
    p.add_argument("-h", "--help", action="help", help=tr("show this help and quit"))
    p.add_argument("--version", action="version", version=f"py-metronome {__version__}",
                   help=tr("show the version and quit"))
    p.add_argument("mode", nargs="?", choices=MODES, default="gui",
                   help=tr("gui (the window, default), tui (full-screen terminal), cli (a line of text), "
                           "devices (list the outputs)"))
    p.add_argument("tempo", nargs="?", type=int, metavar="BPM",
                   help=tr("the tempo, in beats per minute (as --bpm)"))
    g = p.add_argument_group(tr("the beat"))
    g.add_argument("-b", "--bpm", type=int, metavar="BPM",
                   help=tr("the tempo, from {low} to {high} beats per minute (default {default})",
                           low=tempo.MIN_BPM, high=tempo.MAX_BPM, default=tempo.DEFAULT_BPM))
    g.add_argument("-n", "--beats", type=int, metavar="N",
                   help=tr("beats in a bar, 1 to {most} (default 4)", most=settings_mod.MAX_BEATS))
    g.add_argument("-s", "--subdivision", type=int, choices=settings_mod.SUBDIVISIONS,
                   help=tr("clicks in each beat: 1 (none), 2 (eighths), 3 (triplets) or 4 (sixteenths)"))
    g.add_argument("--accent", dest="accent", action="store_const", const=True,
                   help=tr("the first beat of the bar higher and louder (the default)"))
    g.add_argument("--no-accent", dest="accent", action="store_const", const=False,
                   help=tr("every beat the same"))
    g = p.add_argument_group(tr("the sound"))
    g.add_argument("--sound", choices=sounds.SOUNDS, help=tr("wood (the default), woodblock, cowbell, claves, hihat, beep or click"))
    g.add_argument("-v", "--volume", type=int, metavar="PERCENT", help=tr("0 to 100 (default 80)"))
    g.add_argument("--boost", dest="boost", action="store_const", const=True,
                   help=tr("the volume boost: the clicks louder, times the factor of --boost-factor (they may "
                           "distort)"))
    g.add_argument("--no-boost", dest="boost", action="store_const", const=False,
                   help=tr("no volume boost (the default)"))
    g.add_argument("--boost-factor", type=float, choices=settings_mod.BOOSTS, metavar=tr("FACTOR"),
                   help=tr("how much the boost multiplies the clicks: {factors} (default {default})",
                           factors=", ".join(f"{f:g}" for f in settings_mod.BOOSTS),
                           default=f"{settings_mod.BOOST:g}"))
    g.add_argument("-d", "--device", metavar="DEV", help=tr("output device: its number or part of its name"))
    g.add_argument("--keep-awake", dest="keep_awake", action="store_const", const=True,
                   help=tr("a very faint noise between the clicks, so that Bluetooth headphones do not swallow "
                           "them (the default)"))
    g.add_argument("--no-keep-awake", dest="keep_awake", action="store_const", const=False,
                   help=tr("true silence between the clicks"))
    g = p.add_argument_group(tr("other"))
    g.add_argument("--bars", type=int, metavar="N", help=tr("cli: stop after N bars"))
    g.add_argument("--wav", metavar=tr("FILE"),
                   help=tr("cli: write the clicks to a WAV file instead of playing them ({bars} bars unless "
                           "--bars is given)", bars=8))
    g.add_argument("--dots", dest="show_beats", action="store_const", const=True,
                   help=tr("show the marks of the beats: circles in the window, boxes in the terminal, dots on "
                           "the command line (the default)"))
    g.add_argument("--no-dots", dest="show_beats", action="store_const", const=False,
                   help=tr("hide the marks of the beats"))
    g.add_argument("--animation", choices=settings_mod.ANIMATIONS,
                   help=tr("gui, tui: the animation with the beats: pendulum (the window's default), ball, sweep (the "
                           "terminal's default), progress, flash, conductor or none"))
    g.add_argument("--paused", action="store_true", help=tr("tui: start stopped, waiting for the space bar"))
    g.add_argument("--language", choices=list(interface.names()),
                   help=tr("the language of the interface (default: the system's)"))
    g.add_argument("--save", action="store_true", help=tr("save the options given as the new settings"))
    return p


def apply(args: argparse.Namespace, base: Settings) -> Settings:
    """BASE with the options of ARGS that were given; ValueError for bad ones."""
    s = replace(base)
    if args.tempo is not None and args.bpm is not None and args.tempo != args.bpm:
        raise ValueError(tr("the tempo is given twice: {first} and {second}", first=args.tempo, second=args.bpm))
    bpm = args.bpm if args.bpm is not None else args.tempo
    if bpm is not None:
        if not tempo.MIN_BPM <= bpm <= tempo.MAX_BPM:
            raise ValueError(tr("the tempo must be from {low} to {high} BPM, not {value}", low=tempo.MIN_BPM,
                                high=tempo.MAX_BPM, value=bpm))
        s.bpm = bpm
    if args.beats is not None:
        if not 1 <= args.beats <= settings_mod.MAX_BEATS:
            raise ValueError(tr("--beats must be from 1 to {most}", most=settings_mod.MAX_BEATS))
        s.beats = args.beats
    if args.volume is not None:
        if not 0 <= args.volume <= 100:
            raise ValueError(tr("--volume must be from 0 to 100"))
        s.volume = args.volume / 100
    if args.bars is not None and args.bars < 1:
        raise ValueError(tr("--bars must be 1 or more"))
    # La animación, de la interfaz que se abre: la terminal tiene la suya
    if args.animation is not None:
        if args.mode == "tui":
            s.terminal_animation = args.animation
        else:
            s.animation = args.animation
    # las demás, tal como vienen (argparse ya las revisó)
    for name in ("subdivision", "accent", "sound", "boost", "boost_factor", "device", "keep_awake", "show_beats",
                 "language"):
        value = getattr(args, name)
        if value is not None:
            setattr(s, name, value)
    return s.validated()


def list_devices() -> int:
    found = engine.output_devices()
    if not found:
        print(tr("No output devices (is PortAudio installed?)"))
        return 1
    for index, name, rate in found:
        print(f"{index:3}  {name}  ({rate} Hz)")
    return 0


def choose_language(saved: Settings, argv: list[str]) -> None:
    """Pone la interfaz en el idioma de --language, si se dio, o en el guardado, o en el del sistema.
    (Se mira antes de leer las opciones, porque la ayuda misma sale en ese idioma.)"""
    code = ""
    for i, arg in enumerate(argv):
        if arg == "--language" and i + 1 < len(argv):
            code = argv[i + 1]
        elif arg.startswith("--language="):
            code = arg.split("=", 1)[1]
    interface.use(code or saved.language or interface.system_code())
    interface.translate_argparse()


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    saved = settings_mod.load()
    choose_language(saved, argv)
    p = parser()
    args = p.parse_args(argv)
    try:
        s = apply(args, saved)
    except ValueError as exc:
        p.error(str(exc))
    if args.save:
        settings_mod.save(s)
    # Some options belong to one mode only
    if (args.wav or args.bars) and args.mode != "cli":
        p.error(tr("--bars and --wav are for cli"))
    if args.mode == "devices":
        return list_devices()
    if args.mode == "cli":
        from . import cli

        if args.wav:
            return cli.write(s, args.wav, args.bars)
        return cli.run(s, args.bars)
    if args.mode == "tui":
        from . import tui

        return tui.run(s, start=not args.paused)
    from .gui import window

    return window.run(s)


if __name__ == "__main__":
    sys.exit(main())
