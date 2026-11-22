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
- **The whole game** means `tools/harness/prove.py` passed: that test run from the start
  of each of the 66 sections in `tools/harness/sections.py` (every stretch of every stage
  and every boss), each played two ways for a minute: two players with flame holding
  right and fire, and one player with force moving about. That's 132 runs and about
  450,000 frames of game.

Three things about the game itself shape the test. The first two were found by running it
on the original game merely slowed down (`tools/build_rom.py --slow`), which must pass and
at first didn't; the third turned up in the patched ROM and is the same kind of thing:

- Stage scripts wait for the game's loader, which works in whatever time each frame
  leaves over. A faster or slower ROM gets a load done in a different number of frames,
  and what follows happens sooner or later: the same game, arriving at a different
  moment. The test holds the game still while the loader is working, in both runs, so a
  load takes the same number of frames in each. The first minute of every stage has no
  such wait, and is also tested with loads left alone (`--free`).
- The airship's last stretch has a split-screen effect that the game updates every video
  frame, late or not. The few bytes it copies by the clock are excused while it's on;
  what they're copied from is still compared.
- Each screen effect's handler (the split screen is one; "no effect" is another) sets
  itself up on the first video frame after the game chooses it, late or not (`001416`).
  When the frame of game that chooses one runs late in one ROM and on time in the other,
  one has set it up by the end of that frame and the other does it a frame later. The
  handful of bytes and the scroll values a setup writes are excused for as long as the two
  runs disagree about whether it has happened, which was one frame each time it was seen
  (twice in the final battle).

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
- from when the game's loader (`002506`) starts a job until the first frame after it has
  finished, every frame. The loader sometimes unpacks map data while the stage scrolls,
  and a row built from a half-loaded map isn't the row the finished map gives. This was
  missing at first. The whole-game test caught it in the jungle, over the pyramid, as one
  wrong tile in one row;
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

**What isn't covered.** The memory relies on the map data in RAM (`FF3000`-`FF77FF`) not
being changed without one of the routines above being called. The whole-game test found
one such case (the loader) and no other, but it plays each section for a minute with
bots, so a change to the map that only a particular event sets off could still be missed.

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

The stage's later sections and its boss are covered by the whole-game test.

## 4. The object pool and the shots are walked without loops

`patch/objects.s`

**What was slow.** Every frame `01AC62` goes through the 64 object records at
`FFC800`-`FFDFFF` and calls the handler of each one in use. Most are empty most of the
time, and the loop spent 46 cycles on each empty one: load its first word, a long branch,
step the pointer, test for the end, branch back.

**The change.** The loop is written out 64 times with each record's address built in. An
empty record costs 22 cycles. A record in use gets what the loop did for it, in the same
order: its handler is called, two of its bytes are cleared, it goes on the frame's list
unless it's marked for removal, and it's removed if marked or far enough off screen.
The players' shots have 22 records of their own at `FFBFC0`, walked by a loop that does
exactly the same (`018BEE`), and it's written out the same way. About 7.4 KB of new code.

**What it saved.** By itself, 2,130 cycles a frame on the jungle and 2,210 on the airship
(1.7% of a frame). The estimate was 960, for the object pool alone unrolled four times.

## 5. The sprite layers are emptied and joined without loops

`patch/layers.s`

**What was slow.** Sprites are sorted into 64 layers. Every frame `001E6E` emptied all 64
and `001EA2` afterwards joined their chains in order, both with loops over all 64, though
a busy frame uses about ten: 26 cycles a layer to empty, and 36 to pass an empty layer
when joining.

**The change.** Both loops are written out 64 times: 16 cycles a layer to empty, 22 to
pass an empty one and 44 to join a used one (it was 54). The bytes written and their
order are the same.

**What it saved.** By itself, 1,510 cycles a frame on the jungle and 1,610 on the airship.

## 6. The sprite writer's loops

`patch/sprites.s`

**What was slow.** `001F50` writes a sprite table entry for each piece of an object's
picture. For every piece it tested whether the object is flipped top to bottom, jumped
through a register to the code for flipped left to right or not, and kept a copy of the
piece's size in case a flip needed it: 228 cycles a piece. An object with a single sprite
went through a routine of its own, `001EE2`, with a call, a return and a branch back for
each one.

**The change.** The piece loop is written four times, one for each combination of flips,
and the object picks its loop once: 184 cycles a piece when it isn't flipped. The
single-sprite routine's instructions are placed in line, with the rare cases (a position
off the top or the side of the screen) branched to instead of around: about 30 cycles less
a sprite. The entries written are the same.

**What it saved.** By itself, 620 cycles a frame on the jungle and 520 in the dice palace.
That's well under the 2,100 estimated for the piece loop, because far fewer pieces go
through `001F50` in these scenes than the estimate assumed. It should matter more where
the picture is mostly large objects, such as the space shooter's boss, which hasn't been
measured.

## 7. The flame's segments

`patch/flame.s`

**What was slow.** A flame is up to six segments for each player. Each segment's handler
(`0196F4`) ran every frame as a string of calls to six small shared routines, each paying
for its call and return, and three of them fetching the owner's record again: about a
thousand cycles a segment, and a dozen segments with two flaming players.

**The change.** The same handler with those routines' instructions written in place, in
the same order. The owner's record is fetched twice instead of four times. The shared
routines stay where they are for the other shots.

**What it saved.** By itself, 2,320 cycles a frame on the jungle and 1,380 on the airship,
with two players using flame. Nothing for other weapons; their handlers could be done the
same way.

## 8. Pinky Roader's tables

`patch/pinky.s`

**What was slow.** The jungle's boss keeps two tables of 256 words at `FF9000` and
`FF9400`, and on most frames of the fight its handler moves both along by one word
(`05A940` up, `05A962` down), a word at a time: about 11,700 cycles.

**The change.** The same bytes are moved 56 at a time through fourteen registers, from
the end the game's loop started at, so nothing is written over before it's read.

**What it saved.** In the fight with two flame players, 4,580 cycles a frame on average
(3.6% of a frame), and 450 late frames in half a minute instead of 594.

## 9. The collision lists

`patch/collide.s`

**What was slow.** Before anything is tested against anything, `00B250` goes through the
frame's objects, puts each on up to eight lists by the bits of its role byte, and works
out the edges of its two boxes. It tested each role bit in turn, and tested the object's
two flip bits in memory once for each axis of each box: about 300 cycles for an ordinary
object, thirty-odd objects a frame. On the airship it's the costliest single routine.

**The change.** The role bits pick a short piece of code that writes just the lists
needed, by one jump through a table, and the flip bits are looked at once for each box, so
an object that isn't flipped runs straight through. The lists get the same entries in the
same order and the boxes the same edges. The two players and the object at `FFA800` still
go through the game's routine.

**What it saved.** By itself, 680 cycles a frame on the airship and 330 on the jungle,
less than the 1,640 estimated.

## 10. Moving the objects

`patch/motion.s`

**What was slow.** Once a frame `01F6F6` goes down the list of the frame's objects and
adds each one's speed to its position, if bits of the record's byte 2 say to. Most
objects have none of those bits set, because their own code moves them, and the loop
spent 74 cycles finding that out: it fetched the byte, tested it for zero and then tested
each bit, with a long branch each time. There are two copies of the loop, one for when the
camera is still and one for when it's moving. A fight can have 40 objects in the list.

**The change.** The byte is masked down to the bits that matter and one branch passes the
object by, which takes 44 cycles. An object that does move goes through the same sums in
the same order. The last entry of the list is left to the game's own loop, so the
registers and flags come out of the routine as they did.

**What it saved.** By itself, 160 to 230 cycles a frame in the first minute of the
jungle, the airship and the space shooter. It should be worth more in the fights, where
the list is longer, but two runs of a fight drift apart too much to measure a change
this small.

## 11. The sound driver doesn't write the chip what it already holds

`patch/sound.s`

**What was slow.** A write to the YM2612 costs the 68000 about 250 cycles, most of it
waiting for the chip, and each group of writes first has to take the chip from the Z80.
Most of the driver's writes changed nothing. A track with vibrato had its frequency
worked out and written on every tick, though it changes on few of them. And a weapon's
sound effect starts again every few frames, each time loading its instrument into the
channel again: 26 writes, about 7,100 cycles. The flame's does that the whole time fire
is held, for each player.

**The change.** The patch keeps a copy of what every register of the chip was last given;
every write the driver makes goes through one of two routines, and each now notes the
value on its way. A frequency is written only if it differs from the channel's last, and
an instrument is loaded only if any of its 26 values differs from what the channel holds.
When nothing is to be written the chip isn't taken from the Z80 either. The copy isn't
trusted for a channel until the driver has written it since the chip was last reset.

**What it saved.** By itself, 3,800 cycles a frame on the jungle, 3,900 on the airship and
4,700 in the mine, with two flame players.

**How it was proven.** `tools/harness/soundtest.py`: every song (27, for 20 seconds each),
every sound effect and sample (85), and 80 half-minute medleys of a song with effects
asked for over it every few frames, played on both ROMs from switching on. After every
frame the state of both sound chips and the driver's own RAM are compared. In 192 tests
and 55 minutes of sound on each ROM they were the same throughout, apart from the five
times the original was struck by the bug described next. The whole game was also run with
it in, since it's the 68000's code.

## A bug fixed: a sample ending could put 0 in the wrong register

`patch/sample_end.s`. This is the one change that isn't an optimization. Chris decided on
2026-11-21 that it should be fixed; `docs/bugs.md` has the full account.

The Z80 plays the drum and voice samples and the 68000 plays everything else, on the same
chip. A write to the chip is two writes, a register's number and then its value, and the
68000 stops the Z80 whenever it wants the chip. The Z80 raises a flag around each of its
writes so that the 68000 won't stop it between the two halves, except in one place: where
a sample that has played out switches the sample channel off. Stopped there, the Z80's 0
went into whichever register the 68000 wrote last, usually a channel's pitch, and a note
went flat for a moment. The sound driver change above needs this fixed, because the
driver's repeated writes were what put such a register right again a frame later; with
those gone it could stay wrong for seconds.

The fix puts the same flag around that write. The Z80's program has no room, so the
guarded write goes in the Z80's RAM just past its program, and the program's own write
becomes a jump to it. Both are put there when the driver loads the Z80, at power-on.

In the sound test the original was struck five times in 55 minutes of sound and the fixed
ROM never (`--fixed` makes it a failure if it is). With only this fix in the ROM,
everything else the chips were told was the same as the original.

One thing to know when testing: the Z80's program is loaded once, when the machine is
switched on. A saved state from the original game carries the original's Z80 program with
it, so the fix only shows in a ROM played from power-on. The sound test does that; the
whole-game test starts from the original's saved states, so it tests the 68000's side.

## Where things stand

All of the above together (`tools/build_rom.py` with no arguments), against the original,
with two players holding right and fire with flame unless it says otherwise.

One minute from the start of each stage:

| Stage | Late frames, original | Late frames, patched | Work saved per frame |
|---|---|---|---|
| 1, jungle | 81 | 5 | 12,370 cycles (9.7% of a frame) |
| 2, mine | 238 | 1 | 14,440 (11.3%) |
| 3, airship | 479 | 13 | 17,010 (13.3%) |
| 4, dice palace | 31 | 3 | 11,160 (8.7%) |
| 5, Empire's base | 45 | 2 | 12,340 (9.7%) |
| 6, space shooter | 428 | 12 | 20,820 (16.3%) |
| 7, final battle | 73 | 8 | 11,670 (9.1%) |

One minute of the heaviest scenes the survey found (`docs/notes/stages.md`), each from its
section's saved state. The bots can't finish these fights, so this is a minute of the
fight going on:

| Scene | Late frames, original | Late frames, patched | Work saved per frame |
|---|---|---|---|
| The space shooter's boss | 1,214 | 444 | 21,830 cycles (17.1%) |
| The shooter's hangars | 1,056 | 10 | 27,380 (21.4%) |
| The boss rush room | 851 | 40 | 15,950 (12.5%) |
| The last boss | 806 | 34 | 15,730 (12.3%) |
| Pinky Roader | 765 | 84 | 13,640 (10.7%) |
| The fight at the top of the airship climb | 656 | 74 | 14,900 (11.7%) |

In the fights two runs can drift apart where the game waits on its loader, so their
figures are rougher than the first table's.

The same minute with each weapon, late frames in the original and then patched:

| Weapon | Airship, first minute | The space shooter's boss | The last boss |
|---|---|---|---|
| Force | 2, 0 | 148, 3 | 6, 3 |
| Lightning | 20, 2 | 552, 27 | 62, 5 |
| Chaser | 20, 0 | 774, 79 | 91, 9 |
| Flame | 473, 13 | 1,214, 444 | 806, 34 |

So nearly all of the slowdown is gone. What's left is the space shooter's boss with two
flame players, which still loses about seven frames a second, and to a much smaller
degree Pinky Roader and the airship climb. At the shooter's boss a frame of game spends
about 22,600 cycles on sprites, 21,200 on objects (11,500 of that in the boss's own
pieces, `027144`), 12,000 on shots and 10,400 on the star field, which is already as
short as its sums allow.

**How it was all proven.** The whole game (`tools/harness/prove.py`: 132 runs, about
458,000 frames of game, all the same game) with everything in the ROM, and before that
with the first nine changes and the first ten. The first minute of every stage both ways
with loads left alone. The sound test above. The original slowed down passes the
whole-game test too, which is the check that the test doesn't mistake timing for a
change.
