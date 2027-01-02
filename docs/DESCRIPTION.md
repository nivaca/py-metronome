How py-metronome was made
=========================

py-metronome is a metronome with accents, subdivisions and tap tempo, which
runs in a window, in a full-screen terminal or on the command line.
Nicolas Vaughan made it in November 2026.  It did not start from zero: two
earlier programs of mine had already solved most of what a metronome needs
around the clicks themselves.  py-slowdown, a player that slows down
recordings, has a count-in before the music, with a wood click, a tapped
tempo and a trick for Bluetooth headphones; py-tuner, a tuner, has the same
three interfaces that I wanted here, with their options, their settings and
their translation.  Here I explain how it was made, in sixteen stages.

py-metronome is free software, under the GNU General Public License,
version 3 or later.  It uses NumPy (BSD licence) to make the sounds and the
click track, sounddevice (MIT licence) with PortAudio (an MIT-style
licence) for the sound card, and PySide6, the Qt bindings for Python, under
the GNU Lesser General Public License, version 3, for the window; the
terminal interface uses Python's curses module and ncurses (an MIT-style
licence), and Python itself is under the Python Software Foundation
License.

Nicolas Vaughan is Associate Professor of Literature at the School of Arts
and Humanities of the Universidad de los Andes, Bogotá, Colombia.

1. What was taken from py-slowdown and py-tuner
-----------------------------------------------

From py-slowdown I took three things.  The first is its click: a sine at
1760 Hz for the first beat and at 1320 Hz for the others, with a third of
its octave on top, rising in two milliseconds and dying with a time
constant of fifteen.  It sounds more or less like a wood block, and it is
short enough not to blur at 300 BPM.  The subdivisions got a third, lower
pitch (990 Hz) and a lower level, so that the beat is never lost among
them.  The second is the tapped tempo: the median of the intervals between
the last eight taps, not the mean, so that one uneven tap does not move
the result, and a pause of two seconds begins a new count.  The third is
less obvious.  Many Bluetooth headphones fall silent while they receive
silence, and they take some tenths of a second to wake up; in py-slowdown
they swallowed the first clicks of the count-in.  The solution there was a
white noise, very faint (about −62 dBFS), under the whole count, a little
stronger before the first click.  A metronome at 20 BPM has three seconds
of silence between two clicks, so the same noise is here, and it can be
turned off.

From py-tuner I took the skeleton.  The translation (a function `tr()`
that looks up the English text in `locale/es.xml`), the settings in a JSON
file where a wrong value goes back to its default without an error, the
options shared by the window, the terminal and the command line, which
override the saved settings only for that session, the help in the
language of the interface, the five-row digits of the terminal, and the
program that runs the tests in parallel.  All of this was copied and then
adapted; nothing of it had to be designed again.

2. The click track
------------------

The heart of a metronome is where each click falls, and here the easy way
is the wrong one.  A program that sleeps 60/BPM seconds between two clicks
depends on the operating system to wake it up in time, and every late
awakening is heard.  So the clicks are not played one by one: the program
makes a continuous track of samples, and the sound card asks for it in
blocks, from a thread of its own.  The `Clicker` class makes those blocks.
It keeps the position of the next click in samples, as a number with
decimals, and adds the period to it after each click; the click itself
starts at that position rounded.  At 113 BPM and 44100 samples a second
the period is 23415.929... samples, and if it were rounded each time, the
error would pile up and the metronome would drift.  A test plays two
thousand beats at several tempos, and every click is on the sample of
lead + n·period, rounded.

A click is 60 milliseconds long, and it can begin at the end of one block
and end in the next.  The `Clicker` keeps a list of the sounds still
playing, each with the sample where it began, and adds to each block the
part of each one that falls in it.  Another test makes the same three
seconds in one block and in blocks of random size, from one sample to
nine hundred, and both come out equal, sample by sample.

3. Changes while it plays
-------------------------

Every change is heard from the next click, without stopping.  For the
sound and the volume this is simple.  The tempo was not: the position of
the next click was already computed with the old period.  My first
version scaled the time left; it was wrong, and it was also not what a
musician expects.  Now a new tempo counts from the last click: the next
one comes a new period after it, or at once, if that moment has already
passed (from 30 to 120 BPM, for example, when the slow beat is half way).

The bar had a similar problem, which a test found.  The counter of the
beat was advanced after each click, and if the bar was shortened from
eight beats to three while the sixth was sounding, the next click was
the seventh of a bar of three.  Now the counter is put back in its range
before each click, so a bar that is shortened ends at once and the next
click is the first of a new bar.  With a limit of bars (`--bars`), the
first click that would be over the limit is not played, and its position
says where the track ends.

To show the beat that is heard, and not the one that was computed, the
program must know the delay of the sound card.  In each block, PortAudio
says when its first sample will reach the speaker
(`outputBufferDacTime`); the program keeps that time with the number of
that sample, and from them it computes which sample sounds at any moment,
and so which click.  Some systems give zero or nonsense there; then the
latency of the output is used.

4. Three interfaces
-------------------

The command line prints the bar and the beat on one line, rewritten, in a
terminal (`bar   12   ○ ● ○ ○`), or a line for each beat in a pipe
(`12.2`), which a script can read.  It can also write the clicks to a WAV
file without playing them, for practice with a recording or in a digital
audio workstation: then there is no noise and no silence at the
beginning, and the file starts on the first click.

The terminal interface, with curses, shows the tempo in big digits, the
Italian marking under it, and one box for each beat, the accent in another
colour, the one heard filled.  The keys change everything, and each
change is saved.  Two small problems came up.  Each row of the big digits
was centred by its own length, and the digits came out displaced; the
block is now centred as a whole.  And the key help is cut into lines only
at three spaces, as in py-tuner, so that no key is separated from what it
does; a test checks that the Spanish translation keeps those three spaces.

The window, with PySide6, has the tempo in big type, a slider, − and +
buttons and a box, the beats as circles, the one heard lighting up and
fading through the beat, and the subdivisions as small dots under them.
My first version had the space bar and the arrows as shortcuts of the
whole window.  The tests showed that they took the keys away from the
controls: Up in the box of the beats changed the tempo by ten, and Space on
the check box of the accent started the metronome.  Now these keys are
handled only when no control takes them, and the start and tap buttons
never take the focus.  As py-tuner learnt, the window is deleted while Qt
is still whole, so that the process does not crash as it ends.

5. In Spanish
-------------

Every text of the interface is written in English in the code and
translated in `locale/es.xml`; the language is the system's, or the one
chosen with `--language`, in the window's settings or with `l` in the
terminal.  The help of the options and argparse's own words ("usage:",
"options") are translated too, and in Spanish the decimals are written
with a comma.  The Italian names of the tempo are the same in both
languages.  A test reads every call to `tr()` in the code and checks that
the Spanish file has each text, with the same parts in braces, and
nothing else.

6. A woodblock
-------------

The wood click of py-slowdown is a note and its octave, and so it is
heard as a note, a little like a bell.  A real woodblock, the hollow block
that is struck with a stick, sounds otherwise: its modes of vibration are
not harmonics of one another, and that is why it sounds like wood and not
like a pitch.  So I added a fourth sound, made of three modes, at 1, 2.43
and 3.87 times the lowest, each one dying faster than the one below it
(in 18, 9 and 5 milliseconds), over two milliseconds of bright noise for
the blow of the stick.  The lowest mode is at 800 Hz for the beat, 1050 Hz
for the accent and 620 Hz for the subdivisions, lower than the wood click,
as a real block is.  A test checks that the strongest frequency is the
lowest mode and that there is almost nothing at its octave.

7. The same keys everywhere
--------------------------

At first the four arrows all changed the tempo, by one and by ten, and
only in the window and the terminal.  Now they are the same in the three
interfaces: ← and → change the tempo by one, ↓ and ↑ the volume by a
tenth, and the steps of ten went to Page Down and Page Up.  What each key
does is one function (`display.step`), which the window, the terminal and
the command line share.  The command line had no keys before.  It now
reads them when both its input and its output are a terminal, one by one
and without echo (the terminal in cbreak mode, so that Ctrl+C still
works, and put back as it was at the end), and its line shows the tempo
and the volume, so that the keys can be seen to work.  The arrows come as
escape sequences, in two forms according to the mode of the terminal, and
both are read.  There the changes last only for that run, as the options
of the command line do; the window and the terminal save them.

8. The user manuals
-------------------

As for my other programs, there is a user manual in English and one in
Spanish, in LaTeX, with the layout of py-tuner's: each part of the
program in a section, with its keys, its options and what to do when
something goes wrong, and an index.  The pictures are made by a program,
`tools/manual_images.py`, so that they can be made again with each
version.  The window is drawn off the screen, with a fixed beat lit and
no sound behind it.  The terminal interface really runs, in a
pseudo-terminal, with a metronome that makes no sound and stays on one
beat, and pyte, a terminal emulator, reads its screen; Qt then paints
each cell as a dark terminal would.  pyte calls yellow "brown", and the
accent came out grey until I gave that name its colour.  Tests check
that each manual has the version of the program, that its pictures exist
in its language, and that it names every key of the terminal and every
sound.

9. A volume boost
-----------------

At 100% the accent already reaches the loudest sample the card can play,
and over a drum kit that may not be enough.  py-slowdown has a boost for
quiet recordings, and I gave the metronome the same one: a check box,
Boost, beside the volume, which multiplies the clicks by a factor chosen
in the settings (×1.2, 1.5, 1.8, 2, 2.5 or 3; 1.8 unless changed), while
the volume keeps its number.  The terminal and the command line toggle it
with v, and the options `--boost` and `--boost-factor` give it from the
start.  What passes full scale is cut off, as in py-slowdown, so a
boosted click is louder but harder.  For a sound made by the program this
can be said exactly: the accent is cut off when the volume times the
factor passes 1, so the volume's number turns red from there (from 56%
with ×1.8), in the window and in the terminal.  Below that point the
boost only makes the clicks louder.

10. A pendulum
--------------

The circles show which beat is sounding, but not when the next one will
come.  A mechanical metronome shows that with its pendulum, so I drew one,
in the window and in the terminal.  The rod reaches a side exactly when a
beat is heard and swings to the other side through the beat, following a
cosine, so that it slows down at the ends as a real pendulum does.  To be
on time it needs to know how far the beat has gone, and that comes from
the same place as the beat heard: `Metronome.position` gives the last
click heard and the share of its beat that has passed, measured from the
beat itself even when the last click was a subdivision.  The side
changes with each new beat, not with each click (`display.Swing`).  As
on a mechanical metronome, the weight is high on the rod for a slow
tempo and low for a fast one, on a scale of ratios, and it lights up in
the colour of the beat.

In the terminal the first version drew the rod with one slash per row.
At a middle slant it came out broken: the rod moves less than a column
per row there, so slashes and upright bars alternate, and in most fonts
the upright bar stands in the middle of its cell while the slash runs
corner to corner.  It is now a line of Braille dots, two across and four
down in each cell, which is smooth at any slant; only the weight is a
solid block.  The terminal draws it beside the big digits, where there is
room, and leaves it out in a narrow terminal.  Even so it looked thin and
dotted with a line one dot wide, so the rod is now two dots wide.  The
animation is a setting of its own, the pendulum or none (`--animation`,
P in the window, p in the terminal, and a menu in the window), so that
others can be added beside it.

11. More animations
-------------------

Even with a thicker rod, the pendulum in the terminal was not good:
a slanted line cannot be drawn smoothly in cells of text.  So the terminal
got animations that suit it, and the window got them too.  The sweep is
the pendulum seen from above, a marker sliding along a track: it moves by
half cells, a full block on one cell or the right half of one and the
left half of the next, which is smooth enough at any tempo.  The bouncing
ball hops from beat to beat, along a parabola, and lands on the next beat
as it sounds; after the last beat it jumps back to the first, which shows
where the bar begins.  In the terminal it is two half blocks, about round,
and moves by half rows over the boxes, which go down two rows to make
room; in the window its arc is as high as about half the hop, so that a
short hop is a low one.

The window and the terminal now keep an animation each (the pendulum and
the sweep unless changed), since what looks best is not the same in both,
and `--animation` sets that of the interface opened.

12. Letters that always work, and beats that can be hidden
----------------------------------------------------------

P did nothing in the window, as I was told after trying it.  The letters
were handled, like Space and the arrows, only when no control took the
key, and the box of the sound and those of the numbers took every letter:
the first to look for an item by its initial, the others for their text,
though a number has no letters.  Now T, P, V and D are shortcuts of the
whole window, and a small filter lets those four letters through the
number boxes, which Qt would otherwise give the key to before any
shortcut.  A test presses them with the focus on each control in turn.
Space and the arrows stay as they were, since the boxes and the check box
need them.  In the terminal, P and V in capitals now do the same as p and
v.

The circles of the beats, and their boxes and dots, can now be hidden
(D, d, `--no-dots`), for those who want only the animation, or only the
sound and the number of the bar.  The bouncing ball then lands on a faint
line where each circle was.

13. More sounds and more animations
-----------------------------------

Three sounds were added.  The cowbell is that of drum machines: two
square waves at 540 and 800 Hz, with only their odd harmonics up to the
fifth, so that they do not alias, and an envelope of a dry blow over a
short ring.  The claves are a tone at 2500 Hz with a little of a higher
mode, gone in a few milliseconds; the hi-hat is noise differenced twice,
which leaves only its highest part, over four square waves at unrelated
frequencies, as drum machines make their metal.  Every sound still lasts
60 milliseconds, so that none blurs at 300 BPM in sixteenths.  Tests look
for the two tones of the cowbell, the pitch of the claves, and most of
the hi-hat's energy above 3 kHz.

Three animations were added too.  The bar progress is a ring that fills
through the bar, or in the terminal a bar that fills by eighths of a
cell.  The flash lights a panel on each beat, brightest on the accent,
for the corner of the eye.  The conductor traces the usual beat patterns
(down, left, right, up in four, and so on), the hand reaching the point
of each beat as it sounds.  Its first version looked coarse.  In the
window its faint path was drawn as many short translucent lines, whose
ends overlapped into darker beads; it is now one stroke, and the pattern
is scaled to fill its panel.  In the terminal an outline in Braille dots
cannot be fine enough in a canvas of twelve cells by six, so it shows
only the numbers of the beats where the hand marks them, and the hand as
a small square of dots that moves by quarters of a cell.

14. Packages and releases
-------------------------

A release is made as those of py-slowdown are, and most of its tools come
from there or from py-tuner, which has the same libraries as this
program.  An RPM for Fedora, whose `%check` runs the whole test suite on
the installed package, in parallel, and which Copr builds again for each
Fedora; an AppImage, with its own Python and a PortAudio compiled with zig
for old systems, and from it a Debian package, for the APT repository of
my programs, and an installer for any Linux (`.run`); and the wheel and
the source.  There were also installers for Windows and macOS, which
GitHub Actions made on those systems, installed, tried and removed.
Every file is signed with my key, and each signature is checked with only
the published public key before anything is published; the tag is signed
too.  `tools/release.py` does all of it, and sends the release to Zenodo.

Taking these tools over showed some things.  The AppImage's check of its own
Python was still the tuner's, which finds the pitch of a tone; it now makes
a bar of clicks and checks that sounddevice loads the PortAudio inside the
package, which py-metronome now does as py-tuner does, pointing
`ctypes.util.find_library` at it while sounddevice is imported.  And the
command line imported `termios` and `tty` at its top, modules that Windows
does not have, so even `cli --wav` would have failed there; they are now
imported where they are used, and Windows reads the keys with `msvcrt`.  The
terminal interface needs curses, which Windows' Python lacks: the
`windows-curses` package gives it, only on Windows.  The icons of every size
are drawn from the SVG by Inkscape.  The first icon was a pyramid metronome,
which at 16 or 24 pixels became a thin orange triangle like many others; it
was replaced by what a metronome does rather than what it looks like: a
pendulum at one end of its swing, a faint ghost at the other, and four beats
under it, the first accented; the manual pages are made from the program's
own help, so that they cannot say anything it does not.

At first the installers for Windows and macOS were made with every tag.
In December 2026 I stopped publishing them at all.  Each run of those
builds is slow, half an hour or so, GitHub often has no Mac free for it,
and most releases change little for those systems.  The script that made
them, `tools/bundle-installer.py`, stays in the source: whoever needs an
installer for Windows or macOS makes it there, on that system, and the
READMEs and the manuals say how.  Such an installer carries no signature
of mine.  The workflow can still be started by hand, to see that they
build.

15. “Línea de comandos”
-----------------------

In Spanish, the command line is now “línea de comandos” everywhere, in the
interface and in the documentation, never “línea de órdenes”. The release
script, at the same time, began sending the source RPM to Copr first, and
waiting for its builds, which run the tests again on each Fedora: the tag
and the releases on GitHub and then Codeberg come only once they pass.

16. GitHub only
---------------

I stopped using Codeberg. The program, its source and its releases are on
GitHub alone; the copy on Codeberg is private now and no longer kept up to
date, and the release script lost its Codeberg steps, with the helper that
spoke to Codeberg's API. Every page that sent people there names GitHub
instead. The same release found a fault in the script that makes the
AppImage: it tries the AppImage once made, from another folder, and gave it
the relative path of `--output`, which was not found there; it uses the full
path now.

17. The AppImage on a new Ubuntu
--------------------------------

A Latin dictionary of mine, py-words, failed the test of the catalogue of
AppImages, which runs each one on a new Ubuntu 22.04 without network: the
window never opened, and Qt said "no Qt platform plugin could be
initialized".  py-metronome had the same fault.  Since 6.5, the plugin of Qt
for X11 needs `libxcb-cursor` and seven other small libraries that many
systems do not install, and the AppImage counted on the system for them;
Fedora has them all, so I never saw it.  In 0.1.4 the AppImage carries them,
from Debian 10 (built for an old glibc, like the rest of it), pinned by
their SHA-256 sums and with their copyright notices, and loads each one only
when the system lacks it, from the `sitecustomize.py` of its Python, before
Qt starts.  `libxkbcommon-x11` works only with the `libxkbcommon` of its own
version, so the two come together, or both from the system.  The installer
for Linux, made from the AppImage, has them too.  In a container like the
catalogue's, the old AppImage ended after three seconds, and the new one
opens its window.

Testing
-------

There are 210 tests, in thirteen files, which `tools/test.py` runs in
parallel, each file in a process of its own, in about three seconds. They
check the position of every click over two thousand beats at four tempos
and two sample rates, the same track whatever the size of the blocks, the
counter of bars, beats and subdivisions, the changes of tempo, bar, sound
and volume while it plays, the limit of bars, the volume boost and where
it cuts the clicks off, the keep-awake noise and its levels, the WAV file,
which click is heard at a given moment and how far its beat has gone, with
a fake sound card. One test opens the real sound card, when there is one,
and plays a bar at volume zero. They check the shape, level and pitch of
the sounds, the tapped tempo, the settings and their file, the options of
the command line and their errors, the output of the command line in a
terminal and in a pipe, the keys of the terminal interface, its pendulum,
sweep and ball, each animation drawn in a pseudo-terminal, the swing of
the pendulum from beat to beat and the hop of the ball, the whole terminal
interface in a pseudo-terminal, the window off the screen (its controls,
its keys, the beats it shows while it plays), the Spanish translation, the
form of this documentation, the manuals (their version, their pictures,
their keys and their sounds), the packaging (the versions agree in every
file, the spec and the menu entry and the metadata are valid, the pinned
key is the one published, the manual pages are up to date, the AppImage's
launcher), the signing of a release with a throwaway key, and the deposit
for Zenodo.

Besides the tests, the program was run through the sound card from the
command line, and the window and the terminal were looked at, in English
and in Spanish.  The keys of the command line were also tried in a
pseudo-terminal with the real sound card.  The RPM, the AppImage, the
Debian package and the installer for Linux were built here, and the
AppImage and the installer were run; the installers for Windows and macOS
were laid out here, and built and tried on GitHub.  py-metronome has
42 files of Python, with about 8800 lines, of which about 2400 are tests
(the tools of the release are about 3550), and two user manuals in LaTeX.
