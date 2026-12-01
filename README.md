py-metronome
============

*Leer en español: [README_es.md](README_es.md).*

A metronome with accents, subdivisions and tap tempo. It runs in a window,
in a full-screen terminal or as a single line on the command line, in
English or Spanish, and it can also write its clicks to a WAV file.

Each click falls on its exact sample: the position of the next one is kept
in samples with decimals, so that no rounding error piles up, at any tempo
and however the sound card asks for its blocks. After two thousand beats at
113 BPM the last click is still on the sample where it should be.


What it does
------------

- Tempo from 20 to 300 BPM, by one or by ten, with a slider, or tapped
  with the beat a few times. The Italian marking of the tempo (Largo,
  Andante, Allegro...) is shown beside it.
- From 1 to 16 beats in a bar, the first one accented (higher and louder)
  or not.
- Subdivisions of the beat: eighths, triplets or sixteenths, with a softer
  click of their own.
- Seven sounds: wood, woodblock, cowbell, claves, hi-hat, beep and click.
- A volume boost, for playing over a loud instrument: the clicks louder by
  a factor from ×1.2 to ×3 (×1.8 unless changed), the volume keeping its
  number. Where the loudest clicks are cut off, the volume turns red.
- Every change is heard from the next click, without stopping; a new tempo
  counts from the last click.
- The beat heard is shown when it is heard: the delay of the sound card is
  taken into account.
- An animation that arrives with each beat, in the window and the
  terminal: a pendulum (its weight high on the rod for a slow tempo, low
  for a fast one), a ball that bounces from beat to beat, a sweeping
  marker, a ring that fills through the bar, a flash on each beat, or a
  conductor's beat pattern; or none. The window and the terminal keep one each.
- A very faint noise between the clicks keeps Bluetooth headphones awake,
  which otherwise fall silent and swallow the first clicks (it can be
  turned off).
- `py-metronome cli --wav clicks.wav` writes the clicks to a file instead
  of playing them.


Installing
----------

The releases are on [GitHub](https://github.com/nivaca/py-metronome/releases)
and [Codeberg](https://codeberg.org/nivaca/py-metronome/releases), with
packages for Linux, the wheel and the source. Their installers carry all
the program needs (their own Python, Qt and PortAudio), so nothing else
has to be installed.

The installers for Windows and macOS are not published: whoever wants one
makes it from the source, on that system, with the script that I use
(it needs [uv](https://docs.astral.sh/uv/); on Windows also
[Inno Setup](https://jrsoftware.org/isinfo.php), on macOS nothing more):

    uv run python tools/bundle-installer.py --system windows
    uv run python tools/bundle-installer.py --system macos   # (--arch arm64 or x86_64; this Mac's by default)

The installer is left in `build/installers/`. It carries no signature of
mine. Otherwise, the program runs [from the
source](#running-it-from-the-source) on both systems.

- **Windows** 10 or later: `py-metronome-VERSION-windows-x64-setup.exe`. It
  installs for you alone, without administrator's rights (or for everyone,
  if you choose so), with a Start-menu entry, and puts `py-metronome` on the
  PATH, for the terminal and the command line. The installer is not signed
  by Microsoft: if SmartScreen stops it, choose *More info > Run anyway*.
- **macOS** 14 or later: `py-metronome-VERSION-macos-arm64.dmg` (Apple
  Silicon) or `-macos-x86_64.dmg` (Intel). Drag py-metronome to
  Applications. It is not notarized by Apple: the first time, choose *Open
  Anyway* in System Settings > Privacy & Security. The terminal and the
  command line are
  `/Applications/py-metronome.app/Contents/MacOS/py-metronome tui` (or
  `cli`).
- **Linux**: an RPM for Fedora (also in Copr: `sudo dnf copr enable
  nivaca/py-metronome` and `sudo dnf install py-metronome`), which uses
  Fedora's PortAudio and PySide6; a Debian package for Debian 12, Ubuntu
  22.04 and later (also in the APT repository of my programs,
  [github.com/nivaca/apt](https://github.com/nivaca/apt), so that `apt
  upgrade` brings each new version); and, for any Linux with glibc 2.34 or
  later, an installer (`sh py-metronome-VERSION-linux-x86_64.run`, for you
  alone, or with sudo for everyone, with a menu entry and an uninstaller)
  and an AppImage, which needs no installing.
- The wheel and the source, for installing with pip.

Every file is signed with the key in `packaging/RPM-GPG-KEY-py-metronome`
(`FILE.asc`, and `SHA256SUMS` with its signature):
`gpg --import RPM-GPG-KEY-py-metronome`, then `gpg --verify FILE.asc FILE`.


On Android
----------

[py-metronome for Android](https://github.com/nivaca/py-metronome-android)
(also on [Codeberg](https://codeberg.org/nivaca/py-metronome-android)) is
this metronome for the phone: the same clicks, sounds, tap tempo and
animations, written again in Kotlin, with the same settings, which can be
copied between the two (on the phone, Settings > Copy the settings and
Import settings); it plays on with the screen off, with a notification to
stop it. It needs Android 10 or later, and asks only to show that
notification. Its signed APK is in its releases, and it is also in my F-Droid repository,
`https://nivaca.codeberg.page/fdroid/repo`, and can be followed with
Obtainium. The terminal, the command line and the choice of a sound card
are only here.


Running it from the source
--------------------------

From the source, py-metronome needs Python 3.14 or later and PortAudio from
the system (`sudo dnf install portaudio`, `sudo apt install
libportaudio2`). With [uv](https://docs.astral.sh/uv/):

    uv run py-metronome                  # the window
    uv run py-metronome tui              # the full-screen terminal
    uv run py-metronome cli 90           # a line of text, at 90 BPM
    uv run py-metronome cli --bars 4     # four bars, then stop
    uv run py-metronome cli --wav clicks.wav --bars 16 --bpm 100 -s 2
    uv run py-metronome devices          # the outputs
    uv run py-metronome --help

The options are the same for the three modes: `--bpm` (or the number after
the mode), `--beats`, `--subdivision` (1 to 4), `--accent` and
`--no-accent`, `--sound`, `--volume` (0 to 100), `--boost` and
`--boost-factor`, `--animation`, `--no-dots`, `--device`,
`--no-keep-awake` and `--language`. They change the settings for this time
only, unless `--save` is given.


The window
-----------

![The window](docs/img/gui_en.png)

The tempo is changed with the slider, the − and + buttons or the box, and
with the keys when no box has the focus: ← and → by one, Page Down and
Page Up by ten. ↓ and ↑ change the volume by a tenth, and *Boost* (or V)
makes the clicks louder. Space starts and stops. The letters work wherever
the focus is: T taps the tempo, P chooses the next animation (*Metronome →
Animation*: the pendulum, the bouncing ball, the sweep, or none), and D
shows or hides the circles of the beats (*Metronome → Show the beats*).
The output device, the keep-awake noise, how much *Boost* multiplies the clicks
and the language are in *Metronome → Settings*.


The terminal
------------

    py-metronome tui

It starts playing at once (`--paused` waits for the space bar). The keys:

| Key | What it does |
|---|---|
| Space | Start or stop |
| ← / → | Slower / faster by 1 BPM |
| PgDn / PgUp | Slower / faster by 10 BPM |
| ↓ / ↑ | Softer / louder |
| t | Tap the tempo (a few taps) |
| b / B | One beat more / fewer in the bar |
| s | The next subdivision: none, eighths, triplets, sixteenths |
| a | Accent the first beat, or not |
| k | The next sound: wood, woodblock, cowbell, claves, hi-hat, beep, click |
| + / - | Louder / softer, as ↑ / ↓ |
| v | The volume boost, on or off |
| p | The next animation: pendulum, ball, sweep, progress, flash, conductor, none |
| d | Show or hide the marks of the beats |
| l | The next language of the interface |
| q | Quit |


The command line
----------------

In a terminal, the bar and the beat heard are rewritten on one line
with the tempo and the volume (`bar   12   ○ ● ○ ○   120 BPM   80 %`), and
the same keys change them while it plays: ← and → the tempo by one, Page
Down and Page Up by ten, ↓ and ↑ the volume, v the boost, d the dots; q
stops. These changes last
only for that run. In a pipe, one line comes out for each beat (`12.2`).
It plays until Ctrl+C, or for the bars of `--bars`. With `--wav
FILE` nothing sounds: the clicks of `--bars` bars (eight if not given) are
written to FILE, a 16-bit mono WAV file, which begins on the first click.


Settings
--------

The window and the terminal save every change at once, in
`~/.config/py-metronome/settings.json` (under `$XDG_CONFIG_HOME` if it is
set). A value that is missing or wrong in that file goes back to its
default, without an error.


Tests
-----

    uv run python tools/test.py

runs each test file in a process of its own, as many at once as there are
processors (`uv run pytest` runs them one after another). How a release is
made is told in [packaging/RELEASING.md](packaging/RELEASING.md).


Documentation
-------------

- The user manual: [docs/MANUAL_en.pdf](docs/MANUAL_en.pdf) (in Spanish,
  [docs/MANUAL_es.pdf](docs/MANUAL_es.pdf)); `man py-metronome` once the
  RPM or the Debian package is installed.
- [How py-metronome was made](docs/DESCRIPTION.md), and its description in
  Spanish, [DESCRIPCIÓN_es.md](docs/DESCRIPCI%C3%93N_es.md).
- [The open-source software it uses](docs/THIRD-PARTY.md).
- [The changes of each version](CHANGELOG.md).


Licence
-------

py-metronome is free software, under the GNU General Public License,
version 3 or later (GPL-3.0-or-later); see [LICENSE](LICENSE).

Nicolas Vaughan <nicolasvaughan@proton.me>
