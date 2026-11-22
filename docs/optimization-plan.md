# Optimization plan

The candidates found by reading each subsystem, put in one list. Nothing here has been built
or measured yet. Every saving is an estimate worked out from instruction timings and
profile counts, and the working is in the subsystem's notes in `docs/notes/`.

## What has to be saved

A frame has 127,856 cycles. A frame of play in the stretches that slow down takes:

| Stretch (two bots) | Work per frame | Over by |
|---|---|---|
| Airship climb, flame | 105% to 113% | 6,000 to 17,000 cycles |
| Mine, flame | up to 108% | up to 10,000 |
| Space shooter, flame | up to 129% | up to 37,000 |

Going over by any amount loses a whole frame, so a saving doesn't need to be large to
matter: every frame brought back under 100% is a frame of slowdown gone.

## The candidates

Savings are cycles per frame in the airship stretch (`scratch/prof/ship_2p_flame`) unless
noted. "Same memory" means the change should leave the game's RAM identical after every
frame, so `tools/harness/same.py` can prove it. ROM is the new code's rough size where the
notes give one.

| # | Change | Saving | Proof | Notes |
|---|---|---|---|---|
| 1 (done) | **Background: rebuild and send the leading row or column only when a new one comes into view.** Today it's done on every frame the camera moves at all; on the airship 97% of those repeat the same data. | 4,800 (3,000 jungle, 2,300 mine) | Same memory, plus the plane copies | `background.md`. Two things to rule out first: objects that poke blocks into the map, and stages that swap map data, both of which the repeated rebuild hides. The saving in DMA time has to be measured on BlastEm. |
| 2 | **Sound: skip an instrument load the channel already holds.** The weapon sound restarts every few frames and reloads the same instrument each time, about 7,100 cycles a load. | 2,400 (1,850 calm, 4,400 lightning) | Chip state, via the sound test | `sound.md`. Needs a few bytes of RAM. |
| 3 | **Sound: skip a frequency write the channel already holds.** About 70% of them repeat. | 1,800 (1,450 calm) | Chip state | `sound.md`. 12 bytes of RAM. Pairs must be skipped whole. |
| 4 | **Shots: write the flame segment's handler straight through,** with its six helper calls inline and the owner's pointer kept in a register. | 2,400 | Same memory | `players.md`. Other shot handlers would gain the same way. |
| 5 | **Sprites: split the piece loops by flip direction and tighten them.** 228 cycles a piece becomes 184. | 2,100 | Same memory (the sprite table at `E000`) | `sprites.md`. Four copies of each loop, so it's the hungriest for ROM. |
| 6 | **Sprites: stop emptying and joining all 64 layers** when 5 to 11 are used. | 1,300 to 2,100 | Same memory for the unrolled version; the cheaper version leaves the layer table different between frames | `sprites.md` |
| 7 | **Collisions: rewrite the list build** (test the flip bits once per box, sort the roles with a table jump). | 1,640 (980 jungle) | Same memory | `objects.md`. 500 to 600 bytes. |
| 8 | **Objects: unroll the walk of the pool,** with the live-record code inline. | 960, on every frame | Same memory | `objects.md`. 360 bytes. |
| 9 | **Sprites: write single sprites inside the dispatch loop.** | 900 | Same memory | `sprites.md` |
| 10 | **Flame trail: update only the entries that are read,** or unroll all 16. | 800, or 325 | The unrolled version is same memory; the other leaves unread entries different | `players.md` |
| 11 | **Sound: test before calling the panning and note-timeout routines.** | 680 | Chip state | `sound.md` |
| 12 | **Ground tests: fold `00B95A` into its wrapper `00B94A`** and save fewer registers. All three readers found this one. | about 600 | Same memory | `players.md`, `objects.md`, `background.md`. 43 call sites. |
| 13 | **Shots: work out the flicker phase once a frame,** not once a shot. | 480 | Same memory apart from 2 new bytes | `players.md` |
| 14 | **Sound: drop the loop over eight tracks that can never play.** | 330 | Chip state | `sound.md`; see the bug it comes from. |
| 15 | **Sprites: cheaper building of tile DMA commands.** | 300 | Same memory | `sprites.md` |
| 16 | Smaller ones: box comparison order, the motion loop, the column builder, `016BF6`, `0189F6`. | 1,000 or so together | Same memory | Each in its notes |

Added up, with the overlaps taken out, that's roughly **21,000 cycles a frame, about 16% of
a frame**. If the estimates hold, that clears the airship and the mine and takes the edge
off the space shooter without finishing it.

## The space shooter's own candidates

The stage has been read (`docs/notes/shooter.md`). It adds about 24,000 cycles of fixed
work to every frame, whatever is on screen: the star field, a per-line scroll fill, and the
leading column of the background. The column is covered by item 1, which is built.

| # | Change | Saving | Proof |
|---|---|---|---|
| S1 (done) | **The star field's loop** (`0081AE`) moves 200 lines of plane B's scroll table one at a time, at 68 cycles a line. Lines 16 apart always share a speed, so the loop can take each speed once: 44 cycles a line. | 4,190, every frame | Same memory |
| S2 (done) | **Plane A's per-line scroll fill** (`00A4F2`) writes the same value into 224 lines every frame. Skip it when the value hasn't changed. | 3,150 on three frames in four | Same memory |

With those and everything in the list above, the stage's worst stretch should average about
93% of a frame, though its heaviest frames (129%) would probably still run late.

## What isn't in the list yet

- **Bosses.** The bot can't beat one, so none has been profiled.
- **Combination weapons.** No profile uses one.
- **Object handlers.** The costliest kinds (the jungle soldier at 2,400 cycles each, the
  airship's armored soldier at 1,075) have been costed but not picked apart.

## Changes that would alter the game

These came up, save time, and are not in the list because they change what's drawn or
heard. They're Chris's to decide.

- **Leave sprites that are off the left or right edge out of the sprite table.** Saves 1,500
  to 2,300 cycles and would probably remove about a third of the sprite dropout, since those
  sprites count against the hardware's limit per line. The picture changes (for the better).
- **Send only the used part of the sprite table.** 400 to 600 cycles on hardware. The picture
  is the same; unused video memory isn't.

Item 1 is built: see `docs/optimizations.md`. It saved more than estimated (6,500 cycles a
frame on the airship, 5,900 on the space shooter).

## Things in the way

- **ROM space** is settled: Chris said the ROM may grow, so new code goes after the
  original megabyte (`tools/build_rom.py` makes the ROM 128 KB longer).
- **Free RAM** for the sound driver's remembered values and the flicker phase. `FF30`-`FFFF`
  stayed zero through play, and `FB90`-`FCBF` probably does.
- **Sound can't be proven with `same.py`,** because the driver's state follows the clock. The
  sound agent built a test in `scratch/sound/` (every song and effect played from the sound
  test, comparing what the chips end up holding). It needs moving into `tools/`.
- **DMA time.** The profiling emulator undercounts it. Measure anything that changes what is
  sent to video memory with `tools/harness/work.py` on BlastEm.

## Order of work

1. ~~Decide on ROM size.~~ Done.
2. ~~Read the space shooter's stage code.~~ Done. Profiling bosses is under way.
3. Build item 1 (background) first: largest single saving, little new code, and it helps
   every scrolling stage.
4. Then the sound items (2, 3, 11, 14), which help every frame of the game.
5. Then the per-object items, measuring each with `work.py` and proving each with `same.py`
   before the next.
