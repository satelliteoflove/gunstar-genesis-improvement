# Optimizations

Each change made to the game, in the order it was made: what was slow, what was changed,
what it saved, and how it was shown to leave the game the same. The code is in `patch/`,
one file for each. `tools/build_rom.py` builds the patched ROM, and `--only NAME` builds
it with just one of them.

How the numbers are taken:

- **Late frames** are video frames in which the game hadn't finished its work, counted on
  BlastEm over 3,600 video frames (one minute) from the start of a stage, with two bots
  holding flame and pushing right (`tools/harness/same.py` prints them for both ROMs).
- **Work per frame** is from `tools/harness/work.py`, which times every frame of game on
  BlastEm to within a scanline and compares the two ROMs frame for frame.
- **The same game** means `tools/harness/same.py` passed: both ROMs started from one saved
  state and given the same buttons for the same frame of game, with all of RAM, video
  memory, the palette and the scroll values compared after every frame. The few places
  allowed to differ are listed with reasons in `tools/harness/same_ignore.txt`.

## 1. The background is only rebuilt and sent when it changes

`patch/background.s`

**What was slow.** The game keeps a copy of each scrolling plane's tiles in RAM. On every
frame in which the camera had any speed at all, `00A37A` rebuilt the row or column of that
copy just ahead of the camera from the stage's map, and queued a row or column for video
memory. A new row or column only comes into reach every 8 or 16 pixels, so at ordinary
speeds nearly all of that work wrote what was already there. On the airship's climb the
camera creeps at a fraction of a pixel a frame, and about 97% of it was repeated.

**The change.** The patch remembers, for each plane, where the last row and the last column
were built and which were last sent, and skips a build or a transfer that would repeat the
last one. The game's own builders and transfer routines are untouched and are called with
the same values as before; only the decision to call them is new. The memory is thrown
away whenever something else could have changed what the builders would find:

- when the other builder for the same plane writes somewhere that isn't consistent with it;
- when stage code or an object writes a block into the map (`001AB8`);
- when a whole plane is redrawn (`0098AC`, `009AD0`);
- when the menu screens' own version of the routine runs (`00A2FE`);
- and, for transfers only, when a block is sent straight to video memory (`001AB0`). The
  airship's propellers are drawn that way. The original's repeated row transfer writes over
  them wherever it crosses them, and the test caught the patch not doing so, so now it does.

It keeps 28 bytes at `FFFF40`, which the game doesn't use, and adds about 1 KB of code
after the original megabyte.

**What it saved.** One minute from the start of each stage, two players with flame:

| Stage | Late frames, original | Late frames, patched | Work saved per frame |
|---|---|---|---|
| 1, jungle | 81 | 61 | 800 cycles (0.6% of a frame) |
| 2, mine | 238 | 47 | 3,450 (2.7%) |
| 3, airship | 479 | 331 | 6,500 (5.1%) |
| 4, dice palace | 31 | 24 | not measured |
| 5, Empire's base | 45 | 22 | not measured |
| 6, space shooter | 428 | 206 | 5,900 (4.6%) |
| 7, final battle | 73 | 61 | not measured |

The saving is larger than the 4,800 cycles estimated from the profile, because the
profiling emulator undercounts the time transfers to video memory take.

**How it was proven.** The same game on all seven stages, each played two ways for 3,600
video frames: two players with flame pushing right, and one player with force moving
about at random. The planes' copies in RAM are part of what's compared, so a skipped build
that should have happened would show at once.

**What isn't covered yet.** Only the first minute of each stage has been tested. The memory
relies on the map data in RAM (`FF3000`-`FF77FF`) not being changed without one of the
routines above being called; if some later section of a stage loads new map data and keeps
scrolling without redrawing, the test will show it when that section can be reached.

## 2. The space shooter's star field, eight lines at a time

`patch/stars.s`

**What was slow.** The streaming stars are plane B scrolled by a different amount on each
line. For each of 200 lines, every frame, the loop at `0081AE` added the line's speed to
its position and wrote the whole-pixel part to the line's entry in the scroll table, one
line at a time, at 68 cycles a line. That's 13,650 cycles in every frame of the stage,
whatever else is going on.

**The change.** The same sums, done eight lines at a time: one instruction loads eight
positions into the eight data registers, eight adds apply the speeds, one instruction
stores the results, and eight more write the table. It comes to 49 cycles a line. Every
position and table entry gets the value it got before, and the routine leaves the
registers and flags as the original did. It's about 1.9 KB of code, since all 25 groups
are written out.

The notes suggested a faster version that relies on lines 16 apart always having the same
speed. This one doesn't rely on anything and gets most of the same saving.

**What it saved.** About 3,700 cycles on every frame of the stage (worked out from
instruction timings; measured together with the next change, below).

**How it was proven.** The same game on the space shooter, both ways of playing. The
positions and the scroll table are in RAM, so they are compared after every frame.

## 3. The space shooter's scroll lines aren't refilled with the same value

`patch/scroll.s`

**What was slow.** Because the stage scrolls line by line, the scroll routine `00A434`
writes plane A's position into all 224 lines of the scroll table every frame, 3,200
cycles. The camera moves a quarter of a pixel a frame, so on three frames in four it
writes the value already there.

**The change.** The patch remembers the value it last filled with, the frame it did it in
and where the table was. If the fill ran in the frame just before, with the same value, to
the same table, it's skipped. It only applies on the space shooter (`A204` = 20). Other
stages and screens have code of their own that writes the table, and haven't been checked.

**What it saved, with change 2.** One minute of the space shooter with two flame players:

| | Late frames | Work per frame |
|---|---|---|
| Original | 428 | 84.5% of a frame on average |
| With change 1 only | 206 | 79.9% |
| With changes 1, 2 and 3 | 110 | 75.4% |

All three together save 11,800 cycles a frame there, 9.2% of a frame.

**How it was proven.** The same game on all seven stages, as for change 1. The scroll table
is in RAM and is compared after every frame.

**What isn't covered yet.** The stage's boss section, which the test can't reach yet. If
something there writes plane A's scroll lines between two fills, the skip would leave them
alone where the original would write over them, and the test would show it.
