# Changelog

All notable changes to py-metronome.

## 0.1.5 — 2027-01-01

- The documentation was revised, in English and in Spanish: plainer wording,
  no contractions, and curly quotes in the Spanish.
- The READMEs give the present address of the F-Droid repository of
  py-metronome for Android.
- `pyproject.toml` takes uv_build 0.14 too (`<0.15`, was `<0.14`): Fedora
  Rawhide has uv-build 0.14.0, and an RPM build there found nothing to
  build with; 0.14.0 makes the same wheel and source package as 0.13.

## 0.1.4 — 2026-12-17

- The AppImage opens its window on systems without the X11 libraries that
  Qt 6.5 and later needs (a new Ubuntu 22.04 has no `libxcb-cursor`,
  `libxkbcommon-x11` and others, and the AppImage ended at once with "no
  Qt platform plugin could be initialized"): it carries them, from Debian
  10, with their copyright notices, and loads each one only when the
  system lacks it (`packaging/appimage/x11_libs.py`, at the end of the
  `sitecustomize.py` of its Python). The installer for Linux (`.run`),
  made from the AppImage, has them too.
- The Zenodo deposit holds the source of the tag as a `.zip`
  (`py-metronome-VERSION-source.zip`, made by `git archive`, manuals
  included), with its signature, a signed `SHA256SUMS` and the public key;
  before, it was a `.tar.gz`. `tools/zenodo.py` still takes a deposit with a
  `.tar.gz`, as older drafts have.
- The release script (`tools/release.py`) makes the tag with
  the first identity of the signing key as the tagger's address
  (`git -c user.email=…`), so that GitHub shows the tag as verified.

## 0.1.3 — 2026-12-01

- Releases are published on GitHub only; the Codeberg repository is no
  longer kept up to date.
- tools/bundle-appimage.py tries the new AppImage by its full path: the try
  runs from another folder, where the relative path of `--output` was not
  found.

## 0.1.2 — 2026-12-01

- Spanish: “línea de comandos”, not “línea de órdenes”, for the command
  line, in the interface and the documentation.

## 0.1.1 — 2026-11-29

- A new icon: a pendulum caught at one end of its swing, with a faint
  ghost at the other end, and under it four beats, the first one accented.
  It reads better at the small sizes of a taskbar or a menu than the
  pyramid did.

## 0.1.0 — 2026-11-29

The first version.

- A metronome from 20 to 300 BPM, with 1 to 16 beats in a bar, the first
  one accented or not, and subdivisions of the beat (eighths, triplets,
  sixteenths).
- Seven sounds (wood, woodblock, cowbell, claves, hi-hat, beep, click), a
  volume with a boost (×1.2 to ×3), and the tempo tapped with the beat.
- An animation that arrives with each beat heard, in the window and the
  terminal (each its own): a pendulum, a bouncing ball, a sweep, the bar's
  progress, a flash or a conductor's pattern, or none.
  The marks of the beats can be hidden too.
- Each click on its exact sample, without drift; every change heard from
  the next click.
- A window (PySide6), a full-screen terminal (curses) and a command line,
  which can also write the clicks to a WAV file.
- A very faint noise between the clicks, so that Bluetooth headphones do
  not swallow them.
- In English and Spanish, with a user manual in each language (PDF) and
  manual pages.
- Installers for Windows and macOS, an RPM (also in Copr), a Debian
  package (also in the APT repository), an installer for any Linux and an
  AppImage, all signed.
