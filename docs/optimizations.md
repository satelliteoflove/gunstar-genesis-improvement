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
  and every boss), each played five ways for a minute: two players with flame holding
  right and fire; one player with force moving about; and two players holding right and
  fire with a pair of weapons each, for the three pairs whose shots the patch has its own
  code for (flame and flame, flame and chaser, lightning and chaser). That's 330 runs and
  about 1,100,000 frames of game. Changes 1 to 11 were proven when it was the first two
  ways only, 132 runs.

Four things about the game itself shape the test. The first two were found by running it
on the original game merely slowed down (`tools/build_rom.py --slow`), which must pass and
at first didn't; the other two turned up later and are the same kind of thing (the
slowed original does them too):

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
- The test holds the game for the loader by looking at it once a video frame, a little
  before the vertical blank. If a frame of game finishes its work after that look and
  before the blank, the next frame starts without the loader having had its time, and
  that run's load is a step behind the other's from there on. It happened in one run of
  330 (the jungle's pyramid, with flame and flame). The test notices it, compares the
  two runs up to that frame, and says so; `prove.py` then plays the run again with other
  buttons, which moves the timing, until one goes the whole minute.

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
with two players using flame.

**Flame in a pair.** A player can hold two weapons, and a flame paired with another flame
or with chaser has segments with handlers of their own (`019852` and `019B3E`), built from
the same small routines. Both were done the same way later. Flame and flame shares the
single flame's code from the point where a segment is set up. Chaser and flame has its
usual case written straight through, where for every segment but the first three of the
routines come down to copying a position. By itself that saves 2,000 to 2,200 cycles a
frame with two players holding flame and flame, and 1,900 to 2,600 with chaser and flame
(the airship and the space shooter). The other pairs' handlers haven't been touched.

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

**Later (2026-11-29): the flipped cases straight through.** A flipped object's boxes went
through the game's own steps, testing each flip bit in memory. Each of the three ways of
being flipped has its own straight run now, chosen by the value already in a register,
and an object with no roles is passed by with a short branch. The space shooter's boss
has about eight flipped pieces a frame and three dozen objects with no roles: about 280
cycles a frame there (the piece alone against the original: 315 cycles a frame less
before, 600 after).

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

**Later (2026-11-29): four objects to a round.** The loop is written out four times
over, so its count and branch back are paid once for four objects, and the first round
starts partway in to make the number come out. About 36 cycles an object passed by, from
44. At the space shooter's boss, where the list holds about 44 objects, that is about
260 cycles a frame (the piece alone against the original: 1,030 cycles a frame less
before, 1,290 after).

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
value on its way. A frequency is written only if it differs from the channel's last. Of an
instrument's 26 values, only those that differ from what the channel holds are written:
often none, and when a sound effect has changed its own volume since it last started,
just the output levels. A track that moves its sound from side to side wrote the
channel's stereo register on every step, mostly with the value it had, and those writes
are skipped too. When nothing is to be written the chip isn't taken from the Z80 either.
The copy isn't trusted for a channel until the driver has loaded an instrument into it in
full since the chip was last reset.

**What it saved.** By itself, 3,800 cycles a frame on the jungle, 3,900 on the airship and
4,700 in the mine, with two flame players.

**How it was proven.** `tools/harness/soundtest.py`: every song (27, for 20 seconds each),
every sound effect and sample (85), and 80 half-minute medleys of a song with effects
asked for over it every few frames, played on both ROMs from switching on. After every
frame the state of both sound chips and the driver's own RAM are compared. In 192 tests
and 55 minutes of sound on each ROM they were the same throughout, apart from the five
times the original was struck by the bug described next. The whole game was also run with
it in, since it's the 68000's code.

## 12. The space shooter's boss: its chain of pieces

`patch/chain.s`

**What was slow.** The boss at the end of the space shooter is two to three dozen objects
of one kind, and each one's handler (`027144`) works out where it sits from an angle and a
distance, through the sine tables and two multiplies: about 580 cycles a piece and 16,000
in a heavy frame, the costliest routine of that fight.

**The change.** There isn't much to take out, since the multiplies and table reads are the
work. Three things were trimmed in the part that chooses a piece's picture and flips: the
attribute word had its flip bits cleared in memory and then put back, where writing the
finished word once does the same; a word was read twice; and long branches became short.

**What it saved.** About 25 cycles a piece, some hundreds a frame. Too little to measure
in a fight, where two runs drift apart by more than that.

## 13. Lightning and chaser together

`patch/lightning_chaser.s`

**What was slow.** With lightning and chaser both held, a player fires a stream of shots
that follow one another, about fourteen on screen with two players. Each one's handler
(`019206`) ran every frame as calls to five small routines, about 780 cycles a shot. After
the flame setups this pair was the heaviest left: two players with it still lost 117
frames a minute at the last boss and 223 at the space shooter's.

**The change.** The usual case written straight through, as the flame's was: a shot that
is set up and whose owner is still firing. The owner's record is fetched once instead of
three times. The first shot of a stream still calls the game's code to steer.

**What it saved.** By itself, 1,660 cycles a frame on the airship, 2,380 in the jungle,
and 3,200 to 3,800 in the last boss's and the shooter boss's fights, with two players
holding the pair.

## 14. The loop over the objects to draw

`patch/sprites.s` (the part at `draw`)

**What was slow.** Each frame the game goes through the list of objects to draw
(`001C6E`) and calls one routine for an object that is a single sprite and another
(`001F50`) for an object made of several pieces. A profile of the space shooter's boss
fight played properly (`tools/harness/pilot.py`) showed that all of the boss's two dozen
pieces go through the second routine with exactly one piece each, so the call, the
return and the setting up cost more than the piece itself: 540 to 600 cycles an object.

**The change.** The loop is in the patch now and holds both routines. An object of
several pieces gets `001F50`'s first part and then its own copy of the four piece loops,
each ending with the loop's own step to the next object; an object of one sprite gets
its instructions in line, with one test where there were two for a position at the left
edge or off the side. `001F50` used to leave one of two addresses in A0 for its loop to
jump through, and that isn't done: nothing reads A0 before it is loaded again. Every
other register is as the game's loop left it. The players' own sprites still go through
`001F50` as before.

**What it saved.** 1,670 cycles a frame at the space shooter's boss with two players
holding flame and flame (`work.py`, the bots' minute there: 25,470 cycles a frame less
than the original before, 27,150 after), and late frames in that minute went from 470
to 414.

## 15. The players' sprite pieces

`patch/player_pieces.s`

**What was slow.** A player's picture is four or five pieces, drawn by a routine of its
own (`002010`) whose loop tested for each piece whether the player is flipped top to
bottom and jumped through a register to the code for flipped left to right or not: the
same answer for every piece.

**The change.** The loop twice, flipped left to right or not, chosen once for a player,
as the other sprite loops were done in change 6. A player flipped top to bottom, which
no test has seen, and a sprite table that is already full go to the game's own loop. The
position across is tested once for both rare cases (0, and off the side) where the game
tested for each; the two ways agree on all 65,536 positions. Every register is as the
game's loop left it.

**What it saved.** About 42 cycles a piece: 280 to 300 cycles a frame with two players,
in the jungle and at the space shooter's boss.

**How it was proven.** Besides the runs of `same.py`, both ROMs were run from one state
with the same values written into both (positions at the screen's edges, each flip, a
sprite table filling up at the players): 46 cases, all the same. The rare paths for a
piece off the top or the side of the screen were never reached, in this or in any profile
of the original.

## 16. The commands that send a player's tiles

`patch/tile_dma.s`

**What was slow.** When a player's picture changes, the game queues a command for each
piece's tiles to be copied to video memory (`001B86`), building the command's seven
register bytes with shifts and single writes: 314 cycles a command, and they come in
bursts on the frames where a player's animation steps.

**The change.** The same bytes written as longs and with `movep`, in the routine itself
(it is shorter than the game's, so it fits in place) and in line in the two loops that
call it most (`001D08`, `001D7A`). The queue gets the same words and the registers and
flags are left the same.

**What it saved.** 256 cycles a command from 314, and about 94 less for each in the two
loops: about 170 cycles a frame in the jungle with two players, more on the frames
where both players' pictures change. The routine's other callers (six of them) weren't
reached in the runs compared; they get the same code as the two loops that were.

## 17. The status bars

`patch/status.s`

**What was slow.** Every frame, for each player, `00AB08` brings that player's part of
the status bar up to date with seven calls. Four of them do something only when the
player has just picked up or swapped a weapon (a bit of the record's byte 81) and the
rest of the time test their bit and return. With the calls, the returns, the long
branches and the test of which player it is repeated in each, a player's bar took about
840 cycles a frame, in every stage.

**The change.** When the player is in the game and byte 81 is 0, the work is written
straight through: the two weapon icons and the vitality bar's color. Anything else goes
back to the game's own code at the point it would have reached.

**What it saved.** About 360 cycles a player: 740 to 830 a frame with two players.

**How it was proven.** The bots never pick up weapons, so besides the usual runs a
version of `same.py` was used that, in both runs alike, writes new weapons into the
players' slots and sets byte 81 every 150 frames, and drops the vitality below the level
where the bar changes color. A version of the change that ignores byte 81 fails that test
at once; the real one passes it in three stages.

## 18. The flame: its animation in line, and the firing step

`patch/flame.s`

**What was slow.** Each flame segment called the game's animation routine (`0021E8`)
every frame, and then loaded its owner's record again only because that routine had used
the register. And the step that runs once a frame while a player holds fire with flame
and flame (`0185FC`) made four calls and went sixteen times round a small loop that moves
the flame's trail along.

**The change.** The animation routine's instructions are in the segment's code, using a
different register so that the owner needn't be loaded again. The firing step is written
straight through with its calls in line and the trail's loop written out.

**What it saved.** By the instruction counts, about 550 cycles a frame for the
animation and 410 for the firing step at the space shooter's boss with two players.
`work.py` gave 1,180 to 1,670 and 590 to 970 in two runs each; it gives extra when late
frames become frames on time, because a late frame carries a second run of the sound
driver.

## 19. Three small ones in the space shooter and the pads

`patch/arena.s`, `patch/pairs.s`, `patch/pads.s`

- **Keeping the ships on the screen** (`012BA0`): two calls and long branches for each
  ship, written as one piece that the two ships' handlers call. About 150 cycles a frame.
- **The players' shots against the enemies** (`00B532`): the same comparisons in the same
  order with short branches, and the code for a hit moved after the loops so they reach.
  150 to 290 cycles a frame at the boss.
- **The pads' buttons** (`00311E`): three calls for each pad to a three-instruction
  routine, written out. About 140 cycles a frame, in every stage. The flags after it
  differ from the game's, and the next instruction sets them.

## 20. The sound driver: a track's frame written straight through

`patch/sound.s`

**What was slow.** The driver runs every video frame, and twice in a frame of game that
runs late, and it still took 12,000 to 13,700 cycles a run at the space shooter's boss.
Most of that is the frames on which a track plays no new note: each such frame, for each
of ten or so tracks, the driver called a routine for a note's timeout, one for automatic
panning and one for vibrato, whose usual answer is "nothing to do", then worked out the
frequency again through more calls. It also went round a loop of eight tracks that can
never play (`docs/bugs.md`), and every write to the chip jumped out to the patch's copy
of the register and back.

**The change.** Four things, all leaving the chips told the same things in the same
order:

- The loop over the tracks is written out, one test for each of the fifteen, and the
  eight that can't play are left out. Their loop's leftovers (a variable and two
  registers) are set to what it left.
- A track's frame with no new note is one routine for the FM tracks and one for the PSG
  tracks: the timeout, the panning and the PSG's volume envelope are tested for before
  they are called, the vibrato is in line, and in the usual case the frequency is worked
  out and compared with the copy in place. Anything unusual (a new note, a pitch
  envelope, the other panning modes, the mode with four frequencies) goes back to the
  game's code with the registers it expects.
- The automatic panning's step, with its check against the copy of the register, in one
  piece without the jumps out and back.
- The two routines that write the chip hold the whole wait and write.

**What it saved.** On the same work for both (the test's sixteen medleys back to back,
on the profiling core), the driver went from 9,650 cycles a run to 7,710, a fifth less:
470 from the loop, 1,370 from the tracks' frames, 30 from the panning step and 60 from
the writes. At the space shooter's boss it measured 12,070 to 9,730.

**How it was proven.** `soundtest.py` on every song, every effect and the medleys. The
test starts each ROM from power-on and stops the title's song before it begins, and with
this change the loads on the way to that point finish two frames sooner, so the song was
stopped at a different place and left the chips in a different state; the test now stops
the second ROM's song where the driver's memory matches the first's.

## 21. The ground test written straight through

`patch/ground.s`

**What was slow.** Players, soldiers and other things on foot ask what kind of ground is
at a point on the screen: about ten times a frame for two players, and nineteen in the
Empire's base with its soldiers (a profile of the new build at the walker there,
`scratch/prof/base3-new.prof`). Each asking went through three routines: a filter for the
sort of question (`00BA4C` and four like it), a wrapper that saved three registers
(`00B94A`), and the lookup (`00B95A`). The saving, calling and returning came to 106
cycles around a lookup of 175. `docs/notes/players.md` had this down as a lead (6.4).

**The change.** Each of the five filters holds the lookup. It works in D2, where the
answer goes anyway, and saves only what it changes of the other registers: D0's low word
and A0. The wrapper's other callers get the same lookup without a filter. `00B95A` is
left for the routines that call it directly.

**What it saved.** Frame for frame against the build with changes 1 to 20 (`work.py`,
flame and flame, a minute of the bots): 1,047 cycles a frame in the Empire's base's third
wave with two players, where late frames went from 131 to 106; 859 in the jungle's forest
with two players (116 to 105); 779 in the base's first wave with one player (13 to 9).

**How it was proven.** The answer, the registers and the flags a caller can see are the
same by reading: the filters' own tests set the flags as before, and where a filter
returns on the lookup's flags, a test of the answer gives the same ones. Twelve runs of
`same.py` on foot in five stages, with one player and two and six weapons: all the same
game. The whole game (`prove.py`) with all twenty-one: 330 runs and 1,104,637 frames of
game, all the same game, with one run played again because a load fell out of step. The
sound test wasn't run again; nothing the sound driver uses was changed.

## 22. The boss rush's core: its chain of spheres, its floor and its middle

`patch/core_boss.s`

**What was slow.** Chris saw the patched game drop into the 30s of frames a second in the
boss rush room, where the core swings its chain of big spheres. A profile of version 1.1
in three seconds of that attack (the pilot's fight with two players, flame and flame,
flown on the profiling core; `scratch/prof/spheres.prof`) showed the frames averaging
98% of a video frame, with 78 of 258 late, and the core's own code taking a quarter of
each. Three stretches of it stood out:

- The chain's head keeps a history of where it has been: four lists of 160 entries side
  by side at `FF9800` (across, down, which picture, a byte of flags), and each sphere
  takes its place from an entry further back. Every frame the head (`055638`) moved each
  list along one entry to make room for the newest, an entry at a time in two loops:
  12,100 cycles.
- The core redraws its own middle every frame (`05424A`): eight blocks of four cells by
  four, each cell row a transfer of four words to video memory, so 32 transfers. Each
  block went through a routine of the boss's to the game's general one for queuing a
  block (`001AB0`), which works the first transfer's register writes out with long
  shifts and makes the other three by copying and adding in memory: 8,900 cycles to
  queue 256 bytes. This runs through the whole fight, not only while the chain is out.
- The floor's line scroll (`0543DE`), also every frame of the fight: 64 lines stepping
  by a fraction and 47 all the same, a line at a time through moving pointers, 4,700
  cycles.

**The change.** The history's three lists of words are moved as one block, 28 words at a
time through the registers, and the two entries the block's move carries from the end of
one list into the start of the next are put back; the list of bytes is moved eight at a
time with `movep`. The middle's 32 transfers are written straight into the queue from
registers; their places in video memory never change, so those are constants. The
floor's step is added as two words with the carry between them, which saves two swaps a
line, and each line is written at its own offset from one pointer.

**What it saved.** Measured in a new flight of the same fight on the new build
(`scratch/prof/spheres-v13-72-75.prof`): the history takes 6,500 cycles, the middle
3,600 and the floor 2,500, so 13,100 cycles a frame less while the chain is out, a
tenth of a frame, and 7,500 less through the rest of the fight. On BlastEm:

| The boss rush room, two players | Original | Version 1.1 before this | With it |
|---|---|---|---|
| The pilot's fight, flame and flame, two minutes of game: late frames | 3,759 | 203 | 21 |
| The five seconds of game with the sphere attack Chris saw | | 46 | 4 |
| A minute of the bots with flame: late frames | 851 | 4 | 1 |
| A minute of the bots with flame and flame | 1,336 | 26 | 3 |
| The bots with flame: a frame's work, on average | 97% of a video frame | 81% | 76% |

With one player the pilot's fight went from 5 late frames to 1.

**How it was proven.** Each of the three leaves the registers its caller can see and the
flags as the game's code did, by reading: the pointers and D7 end on the values the
game's loops ended on, borrowed registers are put back, and each ends on the game's own
last flag-setting instruction or on none the next instruction doesn't overwrite.
`same.py` can now play a pilot's movie (`--movie`), which is how the sphere attack is
reached: the pilot's fights in the room with two players and with one, all of memory and
video memory compared, the same game through both; and four two-minute runs of the bots
there. The queue of transfers isn't among the memory `same.py` compares, because other
changes queue differently, so a build with only this piece was compared with the queue
included: the same words in the same order through the two-player fight. The whole game
(`prove.py`) with all twenty-two: 330 runs and 1,104,637 frames of game, all the same
game, with one run played again because a load fell out of step. The sound test and the
54 fights were run again on this build for the release, and passed.

Building this turned up a trap in `tools/asm.py`: a `replace` whose length wasn't
written in decimal was left out of the ROM without a word. It stops now.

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

### Version 1.1: all twenty-two changes (2026-11-29)

The build that is released as 1.1, against the original. Its proof: the whole game
(`prove.py`), 330 runs and 1,104,637 frames of game, all the same game; the sound test,
128 tests and 23 minutes of sound on each ROM, all the same, with the sample-end bug
striking twice in the original and not at all in the patched ROM; and the 54 fights of
`docs/fights.md`, the same game in each. From power-on with no buttons, the game's
memory through the logos and the story is the original's a few video frames later on
BlastEm and Genesis Plus GX (13 frames at first, for the longer checksum, then 9, as the
story's loads finish sooner); on PicoDrive it runs the same screens, and the two can't
be matched frame for frame there with either version of the patch.

Late frames over a minute on BlastEm (`tools/harness/work.py`), two players holding right
and fire with flame. One minute from the start of each stage:

| Stage | Late frames, original | Version 1.0 | Version 1.1 | Work saved per frame by 1.1 |
|---|---|---|---|---|
| 1, jungle | 80 | 3 | 3 | 18,190 cycles (14.2% of a frame) |
| 2, mine | 237 | 1 | 0 | 19,880 (15.5%) |
| 3, airship | 473 | 9 | 2 | 22,250 (17.4%) |
| 4, dice palace | 31 | 1 | 0 | 17,210 (13.5%) |
| 5, Empire's base | 45 | 1 | 0 | 18,320 (14.3%) |
| 6, space shooter | 427 | 12 | 2 | 25,920 (20.3%) |
| 7, final battle | 74 | 3 | 1 | 18,160 (14.2%) |

A minute of each of the heaviest scenes:

| Scene | Late frames, original | Version 1.0 | Version 1.1 | Work saved per frame by 1.1 |
|---|---|---|---|---|
| The space shooter's boss | 1,214 | 400 | 116 | 29,230 cycles (22.9%) |
| The shooter's hangars | 1,056 | 7 | 2 | 33,230 (26.0%) |
| The boss rush room | 851 | 38 | 1 | 28,550 (22.3%) |
| The last boss | 806 | 31 | 6 | 22,070 (17.3%) |
| Pinky Roader | 765 | 75 | 5 | 19,890 (15.6%) |
| The fight at the top of the airship climb | 656 | 67 | 23 | 21,060 (16.5%) |

The fourteen weapon setups in three scenes, late frames in the original and then with
1.1. The runs were made afresh, and a few of the original's counts differ from the
older table further down, because a fight's saved state isn't made the same way twice:

| Setup | Airship, first minute | The space shooter's boss | The last boss |
|---|---|---|---|
| Force | 2, 0 | 148, 0 | 6, 3 |
| Lightning | 20, 2 | 629, 8 | 68, 4 |
| Chaser | 20, 0 | 774, 7 | 91, 5 |
| Flame | 473, 2 | 1,214, 116 | 806, 6 |
| Force and force | 10, 0 | 87, 1 | 6, 3 |
| Force and lightning | 23, 0 | not measured | 42, 4 |
| Force and chaser | 36, 0 | 296, 2 | 36, 5 |
| Force and flame | 2, 0 | 147, 0 | 4, 1 |
| Lightning and lightning | 26, 1 | not measured | 31, 4 |
| Lightning and chaser | 10, 0 | 1,179, 33 | 735, 25 |
| Lightning and flame | 7, 1 | 657, 15 | 36, 4 |
| Chaser and chaser | 39, 0 | 211, 1 | 76, 4 |
| Chaser and flame | 550, 3 | 1,320, 202 | 981, 6 |
| Flame and flame | 742, 6 | 1,495, 246 | 1,413, 23 |

(The two not measured: the harness couldn't start those runs at the shooter's boss.)

The whole game frame by frame (`tools/frame_times.py`, a minute of real time from the
start of each of the 66 sections, every frame of game each ROM plays in its minute
counted). Two players with flame: the original gets through 221,854 frames of game with
6.71% of them late, 1.0 through 235,277 with 0.64% late, and 1.1 through 236,377 with
0.18% late (418 frames); the middle frame takes 81% of a video frame in the original and
68% with 1.1. One player with flame: 235,573 frames and 0.60% late in the original, 0.09%
with 1.0 and 0.03% with 1.1 (73 frames; the middle frame 67% and 56%). The README's chart
is drawn from the two-player figures.

Until 2026-11-29 these figures compared only the frames of game both ROMs reached, which
gave 0.55% for 1.0 and 0.15% for 1.1 with two players. That left out what the patched game
goes on to play in its minute, and at the space shooter's boss that is a third of the
minute and the heavier part of the fight: 36 late frames counted that way, 116 in the
whole minute. The stage's figure was 0.13% against the 0.34% it is now, and the release
texts had it beside the boss's 116 late frames a minute, which didn't fit. No other
stage's figure moved by more than 0.02%, and the one-player figures didn't move.

The fights played properly (`docs/fights.md`), 27 of them, flame and flame: with two
players 10.8% of video frames late in the original, 2.5% with 1.0 and 0.7% with 1.1;
with one player 1.6%, 0.4% and 0.3%. In the two-player figure for 1.1, 161 of the 482
late frames are the slow motion the game itself gives the ledge boss's defeat, and 68
are the two scene changes that last a second on any ROM.

What follows is the record as it was written at each point, oldest first.

### Version 1.0: after change 13

All of the above together (`tools/build_rom.py` with no arguments), against the original.
Late frames are counted over a minute on BlastEm by `tools/harness/work.py`, with two
players holding right and fire, using flame unless it says otherwise.

One minute from the start of each stage:

| Stage | Late frames, original | Late frames, patched | Work saved per frame |
|---|---|---|---|
| 1, jungle | 80 | 3 | 12,470 cycles (9.8% of a frame) |
| 2, mine | 237 | 1 | 14,490 (11.3%) |
| 3, airship | 473 | 9 | 17,020 (13.3%) |
| 4, dice palace | 31 | 1 | 11,380 (8.9%) |
| 5, Empire's base | 45 | 1 | 12,450 (9.7%) |
| 6, space shooter | 427 | 12 | 21,020 (16.4%) |
| 7, final battle | 74 | 3 | 12,010 (9.4%) |

One minute of the heaviest scenes the survey found (`docs/notes/stages.md`), each from its
section's saved state. The bots can't finish these fights, so this is a minute of the
fight going on:

| Scene | Late frames, original | Late frames, patched | Work saved per frame |
|---|---|---|---|
| The space shooter's boss | 1,214 | 400 | 22,350 cycles (17.5%) |
| The shooter's hangars | 1,056 | 7 | 27,670 (21.6%) |
| The boss rush room | 851 | 38 | 16,150 (12.6%) |
| The last boss | 806 | 31 | 15,790 (12.3%) |
| Pinky Roader | 765 | 75 | 13,830 (10.8%) |
| The fight at the top of the airship climb | 656 | 67 | 14,950 (11.7%) |

In the fights two runs can drift apart where the game waits on its loader, so their
figures are rougher than the first table's.

A player holds one weapon or a pair, which makes fourteen setups. Each of them for the
same minute in three scenes, late frames in the original and then patched:

| Setup | Airship, first minute | The space shooter's boss | The last boss |
|---|---|---|---|
| Force | 2, 0 | 148, 2 | 6, 3 |
| Lightning | 20, 2 | 629, 41 | 68, 7 |
| Chaser | 20, 0 | 774, 45 | 91, 6 |
| Flame | 473, 9 | 1,214, 400 | 806, 31 |
| Force and force | 10, 2 | 200, 1 | 8, 4 |
| Force and lightning | 23, 2 | 286, 37 | 42, 5 |
| Force and chaser | 36, 1 | 328, 10 | 44, 6 |
| Force and flame | 1, 0 | 147, 6 | 4, 3 |
| Lightning and lightning | 26, 2 | 112, 5 | 31, 4 |
| Lightning and chaser | 10, 0 | 1,179, 220 | 735, 80 |
| Lightning and flame | 4, 1 | 694, 165 | 35, 5 |
| Chaser and chaser | 39, 0 | 552, 17 | 73, 6 |
| Chaser and flame | 597, 22 | 1,320, 493 | 981, 42 |
| Flame and flame | 742, 59 | 1,495, 626 | 1,413, 197 |

(Lightning and lightning at the shooter's boss is from the build before change 13, which
doesn't touch that pair; the harness couldn't start that one run on the final build.)

**The whole game, frame by frame** (`tools/frame_times.py`, 2026-11-29). A minute from the
start of each of the 66 sections, the work of every frame of game measured on both ROMs,
and the same frames of game compared (a ROM that runs late gets through fewer frames of
game in its minute, so the figures above, which count a minute of video, aren't the same
thing). With two players using flame: 221,854 frames, 6.71% late in the original and 0.55%
with the patch; the middle frame takes 81% of a video frame in the original and 71% with
the patch. With one player using flame: 235,573 frames, 0.60% late in the original and
0.09% with the patch (67% and 60%). So the slowdown is mostly a two-player matter. With
one player the original's worst sections are the Empire's base's first and second waves
(232 and 278 late frames in the minute, 41 and 71 with the patch) and the space shooter's
boss (255, and 4 with the patch). The one-player runs start from the force states with
flame written into the weapon slot. `tools/readme_chart.py` draws the README's chart from
the two-player figures.

**The space shooter's boss, played to win** (`tools/harness/pilot.py`, 2026-11-29). The
figures above come from bots that hold fire and move at random. They don't aim at the boss
or avoid its attacks, so they don't show what a real fight puts on the screen. The pilot
does: at each decision it keeps the emulator's state, plays each plan it could follow (a
way to face, a way to move) ahead for about three quarters of a second, scores what
happened (vitality lost, damage done, where the ship ended up), puts the state back and
plays the best one. It writes nothing to the game's memory during the fight. What comes
out is a movie, the buttons for each frame of game, which `pilot_replay.py` plays on both
ROMs, checking that they play the same game, and `video.py --movie` records.

| The fight | Original | Patched |
|---|---|---|
| **Two players, flame and flame**: real time until the boss's vitality is gone | 62.9 seconds | 48.2 seconds |
| late video frames, to the end of its explosion | 1,315 of 4,203 (31%) | 378 of 3,266 (12%) |
| speed | 69% | 88% |
| **One player, flame and flame**: real time until the boss's vitality is gone | 56.1 seconds | 45.8 seconds |
| late video frames, to the end of its explosion | 657 of 3,697 (18%) | 25 of 3,064 (0.8%) |
| speed | 82% | 99% |
| **Two players, flame and lightning**: late video frames | 267 of 2,635 (10%) | 62 of 2,430 (3%) |

With two players the boss's vitality is gone after 42.8 seconds of game, and player 1 has
86 vitality of 100 left; with one player it takes 45.3 seconds of game, and 88 is left.
With flame and lightning, whose short beam does far more damage up close, two players
beat it in 34 seconds of game with no vitality lost. Both ROMs play the same game through
each fight. The game is held for the loader during these runs, as in `same.py`, for 8 or 9
video frames in each fight; those aren't counted as late.

A fight fought properly is heavier than the bots' minute at the boss. One player with
flame and flame loses 18% of the original's video frames here, where the bots' minute
with one flame player lost 7%. So the boss is slow in the original for one player too,
and that is the fight the patch brings to full speed.

**Every fight, played properly, and changes 14 to 20** (2026-11-29). The pilot was then
given every boss and mid-boss, 27 fights with one player and with two, and each was
played back on the original, on the patch as it stood after change 13 and on the build
with changes 14 to 20 (`docs/fights.md` has every fight). Over all of them, with two
players holding flame and flame, 10.8% of video frames were late in the original, 2.5%
with the first thirteen changes and 1.0% with all twenty; with one player 1.6%, 0.4% and
0.3%. About a fifth of what's left in the two-player figure is the slow motion the game
itself gives one boss's defeat. The fights that were still plainly slow:

| Two players, flame and flame | Original | Changes 1 to 13 | Changes 1 to 20 |
|---|---|---|---|
| The space shooter's boss | 34.2% | 9.4% | 4.1% |
| The boss rush room (two minutes of it) | 34.3% | 10.6% | 3.2% |
| The boss in the orange room, final stage | 10.2% | 5.1% | 2.8% |
| The last boss | 14.5% | 3.7% | 1.4% |
| The fight at the top of the airship's climb | 18.0% | 3.2% | 1.2% |
| The helicopter | 20.6% | 2.5% | 0.7% |
| Seven Force in the mine | 13.5% | 1.5% | 0.2% |

A profile of the patched game in the heaviest six seconds of the space shooter's boss
fight (`pilot.py --core trace`, `pilot_replay.py --prof`) is where changes 14 to 20 came
from. It showed that the frames still late there were 0 to 12,000 cycles over, with a
late frame costing about 20,000 cycles more than one on time because the sound driver
and the video updates run a second time in it; so each 1,000 cycles saved cleared about
a tenth of them. The bots' minute at that boss (`work.py`, two players, flame and flame)
went from 470 late frames in 3,120 to 267 in 3,323 with changes 14 to 19, before the
sound driver's.

Three things found in that profile weren't done. Skipping the flame's test against the
background while the owner is a ship (about 1,000 cycles a frame) rests on the stage's
table of tile kinds being all zero, which was seen and not proven. Moving the star
field's lines in groups of equal speed (about 1,650) rests on lines sixteen apart always
having the same speed. And taking the Z80's bus once for a new note's three writes (150
to 250) would shift when sampled sounds are fed by a little.

**The whole game again, with all twenty** (2026-11-29, `tools/frame_times.py` with flame
and flame; `docs/data/frame-times-2p-flame+flame-new.json` and the one-player file). A
minute of the bots in each of the 66 sections: with two players 13.6% of the original's
frames of game were late and 0.44% of the new build's; with one player 1.2% and 0.05%
(counted over the frames of game both ROMs reached, as `frame_times.py` did then).
With one player no section has as many as 1% of its frames late. With two, twelve
sections do, and all of them come in bursts of a few seconds:

| Two players, flame and flame, the bots' minute | Original | Changes 1 to 20 | Where the burst is |
|---|---|---|---|
| Empire's base: the third wave | 18.8% | 4.3% | The walker with soldiers riding it, seven seconds |
| Airship: the run to the boss | 34.6% | 2.8% | The helicopter's arrival |
| Dice palace: the boss on square 18 | 23.3% | 2.6% | Three bursts in the second half minute |
| Jungle: the forest | 22.2% | 2.6% | Two bursts |
| Final battle: the boss in the orange room | 8.4% | 2.1% | |
| Airship: the fight at the top of the climb | 45.2% | 2.1% | |
| Empire's base: the run to the checkpoint | 18.5% | 2.0% | The same walker, the first ten seconds |

**The walker, played properly** (2026-11-29). The pilot flew the first ten seconds of the
run to the checkpoint, where the walker is waiting. With two players the walker is
beaten in about two seconds, and the ten seconds have 79 late frames in the original, 30
after change 13 and 16 after change 20, fifteen of them in the 70 frames of game in which
the walker is being hit and blows up. With one player there are 6, 0 and 0. So what the
bots show there for seven seconds, a player sees for about one. A profile of that burst
on the new build shows nothing large: sprites, objects, collisions, the shots and the
players are each 14,000 to 28,000 cycles, in code this patch has already been through,
and the sound driver is busier than usual (83 new notes a second, mostly effects). Change
21 came from it.

The late frames in the Empire's base are about 30 scanlines over, some 15,000 cycles,
which is further over than anything left in the boss fights. Nothing has been profiled
there since the patch: the profiles so far were of the airship's climb and the space
shooter's boss. The bots there stand in the enemies' fire with vitality that never runs
out, so a pilot's fight with the walker would say more surely how much of it a player
sees.

**Where the work stopped** (2026-11-29). What's left with two players is short bursts of
late frames when something big blows up, about a second at a time, and nothing to speak
of with one. Chris's view is that a brief slowdown at such a moment is a nice effect and
doesn't need fixing, so no more savings are being looked for. One more was looked into
later the same day at his asking, the sphere attack in the boss rush room, which wasn't a
brief burst but several seconds in the 30s of frames a second: change 22.

**The space shooter's boss with its wings spread, looked at and left** (2026-11-29). Chris
pointed at a second dip in the reel: the boss in its blue winged form, about 0.7 seconds
at 41 to 45 frames a second, 25 late frames in 45 of game (frames 1,232 to 1,276 of the
pilot's two-player fight, flame and flame). Each frame's work through that fight was
measured on BlastEm (`work.py --movie`): the work steps up by a tenth of a frame when the
form begins and climbs to 95 to 99% of a video frame, and the late frames' own work is 0
to 10% over, 3 to 4% in the middle (4,000 to 5,000 cycles). A profile of that very
moment (`tools/harness/transplant.py`, which copies the game's memory from BlastEm into
the profiling core; `scratch/prof/bird-reel.prof`) shows why: with the wings open the
boss is 29 objects where it was 15, and each costs about 1,200 cycles between its handler
(change 12), the object walk, its sprites and its collisions. Per frame of game: sprites
27,600, the boss's pieces 15,700, the two players' 15 flame segments 17,000, collisions
11,400, the star field 10,400, the players 7,700, and the sound driver 11,700 a video
frame. All of it is code this patch has been through, and there is no routine of the
form's own.

What could still be taken out there comes to 2,500 to 3,500 cycles: about 30 cycles a
piece from the pieces' handler (900); the flame's test against the background, skipped
for ships (1,000, and it rests on the stage's table of tile kinds being all zero); and
the star field by speed group (700 to 1,700 against the present eight-at-a-time loop,
and it rests on the speeds repeating every sixteen lines, `docs/notes/shooter.md` 6.1).
That would clear a third to a half of those 25 late frames and leave the dip there, and
two of the three would rest the patch's "same game" on conditions that aren't proven.
Chris agreed to leave it as it is.

What was left before changes 14 to 21 (these figures are the bots'):

- The space shooter's boss with any setup that has flame in it other than force and
  flame, and with lightning and chaser: 165 to 626 late frames a minute, down from 694
  to 1,495. It is the one fight still plainly slow with those setups. Its time is spread
  thin: in a heavy frame about 31,000 cycles go on sprites, 25,000 on objects (16,000 of
  that the boss's own pieces), 13,700 on the sound driver each video frame, 12,600 on
  collisions, 10,300 on the star field and 20,000 on the players and their shots (measured
  before changes 12 and 13), and no routine left in it stands out. A late frame there is 1% to 10% over, so each further
  percent would clear some.
- Flame and flame at the last boss (197) and lightning and chaser there (80).
- Everything else measured is under 80 a minute, and most of it under 10.

**The intro, from power-on.** The tests above start from saved states, so the logos and
the story were checked separately (2026-11-28), both ROMs from switching on with no
buttons pressed. The patched ROM reaches each screen 13 video frames (0.2 seconds) after
the original, because the game adds up the whole ROM at start-up and the ROM is an eighth
bigger; a build with only the bug fix in it is the original exactly, 13 frames later, in
memory and in what the sound chips hold. With the whole patch, the story's three loads
each take one video frame fewer, so its pictures change one to three frames sooner
against the music. Up to the first of those, about 20 seconds in, the sound chips hold
the same thing in both ROMs frame for frame, through a song that moves four channels
between left, right and center several hundred times. The sound driver runs exactly
once a video frame through the story in both.

**How changes 14 to 20 were proven** (2026-11-29). Each piece was built alone and played
against the original in five to eight runs of `same.py`. Then all twenty together: the
whole game (`prove.py`), 330 runs and 1,104,635 frames of game, all the same game, with
one run played again because a load fell out of step; the sound test, 128 tests and 23
minutes of sound on each ROM, all the same, with the sample-end bug striking twice in
the original and not at all in the patched ROM; and the 54 fights above, the same game
in each.

**How it was all proven.** The whole game (`tools/harness/prove.py`): 330 runs, about
1,100,000 frames of game, all the same game, with everything in the ROM. One run had a
load fall out of step and was played again with other buttons, and two of the lightning
and chaser runs on the airship had to start from flame's saved state because the bots
couldn't get there with lightning. Before that, the two-way version of the test (132
runs) passed with the first nine changes, the first ten and the first eleven with the
bug fix. The first minute of every stage both ways with loads left alone, with those
eleven. The sound test above, on the final ROM. The original slowed down passes the
whole-game test too, which is the check that the test doesn't mistake timing for a
change.
