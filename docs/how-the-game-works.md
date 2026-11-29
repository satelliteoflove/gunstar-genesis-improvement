# How the game works

What's been learned about Gunstar Heroes (USA) from running it and reading its code. Addresses
are 68000 addresses in hex. RAM addresses are written without the leading `FF`, so `A280`
means `FFA280`. The subsystem notes in `docs/notes/` go deeper on each part.

Everything here was checked against the code or a run unless it says "probably".

## The shape of a frame

The game doesn't have a main loop in the usual sense. All of a frame's work happens inside
the vertical blank interrupt, and what would be the main loop only does background jobs.

**The vertical blank interrupt, `000BB2`.** It waits for the VDP's vertical blank flag, calls
`001416` (a per-screen video hook chosen by `F74A`) and `000F9C` (display on or off), then
looks at the byte `F704`:

- `F704` is 0: the frame before is still being worked on. This interrupt has landed in the
  middle of it. It turns interrupts back on, runs the sound driver once (`000C88`), and
  returns to the unfinished work. **This is a late frame**, and it's what slowdown is: the
  picture and the game both stand still for it.
- `F704` is 1: the last frame finished. It clears `F704` and does a whole frame:

| Step | Routine | What it does |
|---|---|---|
| 1 | `000F4C` | Writes 18 VDP registers from their copies at `F7D2`-`F7F4`. |
| 2 | `000D36` | Video memory updates, with the Z80 stopped: the whole sprite table (640 bytes from `E000`) and the palette (128 bytes from `E300`) by DMA, then every command waiting in the DMA queue (below `F400`, pointer at `F70C`), then fixed-size transfers for the status bar and some stage graphics when their flags are set. |
| 3 | `003066` | Reads both pads (Z80 stopped again), with the button layout from the options. |
| 4 | | Interrupts back on (`move #$2300,sr`), so the next vertical blank can interrupt what follows. |
| 5 | `000C36` | Pause toggle. |
| 6 | `000C88` | Sound: a delay counter, a queued sound request, then the sound driver at `065600`. |
| 7 | `003630` | Steps the random number generator (`FF08`). |
| 8 | `000CCA` | Counts the frame in `A280`, then jumps to the current screen's handler through the table at `000CE2`, indexed by `A284`. During play that's `01F566`. **Nearly all the game's work is in here.** |
| 9 | `000FB4` | Palette fades. |
| 10 | `0012F4`, `00134A` | Queue the DMAs for the horizontal scroll table and the vertical scroll values. |
| 11 | | Sets `F704` to 1: the frame is done. |

So a frame is on time if steps 1 to 11 fit between one vertical blank and the next, which is
127,856 cycles of the 68000 on an NTSC machine (262 lines of 488). If they don't, the next
interrupt finds `F704` at 0, runs the sound driver a second time for the same frame of game,
and the game shows the old picture for one more sixtieth of a second.

A frame that runs over by a little costs as much as one that runs over by a lot: either way
a whole video frame is lost, and most of that lost frame is then spent idle. In the worst
stretch found so far the work is about 105% to 113% of a frame, so it loses one frame in three
while the processor sits idle for a quarter of the time.

**The background loop, `000434`.** Outside the interrupt the processor runs `jsr $2506` over
and over. `002506` works through a list of graphics loading jobs (`F720` is the current job,
`F724` the list). Compressed graphics are unpacked into a buffer at `B400` by `002712` and
handed to the DMA queue, so stages load their enemies' graphics in the time left over after
each frame's work. When there are no jobs the loop spins, 84 cycles a turn. Counting its turns
is how `tools/harness/load.py` measures idle time.

## Screens

`A284` holds the current screen, as an offset into the table at `000CE2`. `A286` is the
screen's own step counter (each handler starts by setting itself up when it's 0).

| `A284` | Handler | Screen |
|---|---|---|
| 00 | `00048C` | Start-up check |
| 08 | `01B5B0` | Title and its menu |
| 18 | `01CDFE` | The opening story |
| 1C | `01E18C` | Between title and weapon select |
| 20 | `01E2D6` | Weapon select |
| 28 | `01EB52` | Stage select |
| 34 | `01F4DE` | Stage loading |
| 38 | `01F566` | Playing |
| 3C, 40 | `01FBEE`, `0200AC` | Leaving play (which is which isn't known yet) |

The others (04, 0C, 10, 14, 24, 2C, 30, 44, 48, 4C, 50) haven't been identified.

## A frame of play, `01F566`

It calls these in order. Cycles are per finished frame in the heaviest stretch profiled (two
players with flame on the airship climb, `scratch/prof/ship_2p_flame`), where a whole frame's
work came to about 135,000 against the 127,856 available.

| Routine | Cycles | What it is |
|---|---|---|
| `01F8EA` | 0 | Nothing (a bare `rts`). The code after it at `01F8EC` toggles a debug display; see below. |
| `01F6F6` | 3,500 | Moves every object by its speed, and shifts them against the camera's movement |
| `00A630` | small | Moves the camera |
| `00B188` | 20,500 | Collisions between objects: builds a hit box for each object that has one, sorts them into eight lists, and tests players against enemy attacks, enemies against the players' shots, and things standing on platforms against the platforms |
| `001E6E` | 1,800 | Empties the sprite list's 64 layers |
| `01F686` | small | A pause-screen check |
| `00F0E2` | 16,400 | The players (`00F158` once for each): state, weapon, tests against the ground |
| `018BE6` | 15,400 | The players' shots, 22 records at `BFC0` (`0196F4` for each flame segment) |
| `00391C` | 1,400 here | Stage-specific code. Small on the airship, but 14,000 on the space shooter |
| `038882`, `0295D0` | small | Not read yet |
| `01ABC8` | 13,600 | Every other object: enemies, their shots, explosions, items |
| `00A82A` | 1,900 | The status bar, and a second player joining in |
| `01F914` | small | Timers |
| `001C32` | 23,600 | Builds the sprite table from every object that wants drawing |
| `00A37A` | 9,000 | The background: rebuilds the leading row or column of the tile map and queues it for video memory |
| `0013A0` | 0 | The debug display's end of frame |

Outside `01F566`, the sound driver costs about 12,500 cycles each time it runs. It runs
again on a late frame, but by then the frame is already lost, so only the first run counts
against the frame. The video update `000D36` was 2,200 and the pads 1,500. The profiling
emulator charges much less for DMA than the hardware takes, so the video update's real cost
is higher than that; `tools/harness/work.py` on BlastEm is the measure to trust for it.

No one routine is the problem. The time is spread over six or seven systems of similar size,
which is why the game has no easy fix, and also why a modest saving in each would be enough
for most of the slowdown: the heavy scenes are only 5% to 15% over.

## Objects

Things in the game are 96-byte (`$60`) records. Two special ones are the players, at `A400`
and `A600` (these are bigger, `$200` apart), and there's one more at `A800`. The general pool
is 64 records from `C800` up to `E000`, which `01ABC8` walks every frame.

| Offset | Meaning |
|---|---|
| `00` (word) | The object's kind, 0 for a free record. It's the offset of the kind's handler in the table at `00054C`, which has 409 entries (370 different routines). |
| `02` (byte) | Flags. Bit 4: remove me. Bit 1: remove me when I'm well off screen. Bit 7 and others choose how it's drawn. |
| `08` (long) | The current animation frame's data |
| `0C` | Animation timing |
| `0E` (word) | Tile number and attribute bits for its sprites |
| `10`, `14` (words) | X and Y on screen |
| `20` (byte) | Which of the 64 sprite layers it's drawn in |

For each record in use, `01ABC8` calls the kind's handler, clears bytes `22` and `47`, adds the
record to the list of things to draw (`ED00` up, end pointer in `F758`), and removes it if it
asked to be, or if bit 1 is set and it's outside a box around the screen.

The players: vitality is the word at `A424` and `A624`. The weapon is the byte at `A46F`
(4 force, 8 lightning, 12 chaser, 16 flame).

## Sprites

`001C32` runs last. It goes through the two players, the record at `A800` and the draw list,
and writes sprite entries into a copy of the sprite table at `E000` (80 sprites of 8 bytes,
which is all the hardware has). Each object picks one of 64 layers with byte `20`, and each
layer is a chain of sprites; `001EA2` then joins the chains by writing the link bytes, with
layer 0 first, which puts it in front. Objects made of several sprites go through `001F50`,
and single-sprite ones through `001EE2`. `docs/notes/sprites.md` has the formats and costs.

## Sound

The driver at `065600` runs on the 68000, once every vertical blank. It is Sega's SMPS 68k,
from the same line as Sonic 1's driver: tracks of `$30` bytes each from `F840`, note data
read a byte at a time with commands from `E0` up, and drum samples played by a small Z80
program. About a third of each call goes on writes to the sound chip, most of which repeat
what the chip already holds. See `docs/notes/sound.md`.

## Stages

`A204` holds the stage number times 4. Values 0 to 12 are the four stages on the stage
select, left to right (the jungle, the mine, the airship, the dice palace), and 16, 20 and
24 are the three that follow once those are done (the Empire's base, the space shooter, the
final battle). `A208` has a bit for each of the first four finished. The loading screen reads
`A204` on its second frame, and changing it on the first is how the harness starts any stage.
Within a stage, the stage's script keeps its place in `A950`, in steps of 4, and each stage
has one checkpoint, chosen by a word per stage at `A212`. (`A202`, once taken for the section,
is the players' vehicle: on foot, the mine cart or the space ship.) `docs/notes/stages.md`
has how the sections run, how the harness reaches each one, and a survey of every section.

How bad the slowdown gets, with two bots playing crudely for a minute each (they can't beat
bosses, so this is only the opening stretch of each stage):

| Stage | Worst second | Notes |
|---|---|---|
| 1, jungle | 4 frames late | Bursts when a crowd is blown up together |
| 2, mine | 22 late | With flame |
| 3, airship | 24 late | The climb; steady slowdown with only three soldiers on screen |
| 4, dice palace | 7 late | |
| 5, Empire's base | 14 late | |
| 6, space shooter | 31 late | The worst found: half speed for seconds at a time |
| 7, final battle | 17 late | Only the first room and boss seen |

A later survey of every section, bosses included (`docs/notes/stages.md`), found worse: with
two flame players holding fire, the space shooter's boss averages 24 late frames a second
over a minute, and Pinky Roader, the space stage's boss rush room and the last boss 13 to 15.

## Things found on the way

- **A CPU meter left in the game.** `0013A0` and the routines after it flick the backdrop
  color through its 16 values on the scanline where the frame's work ends, when bit 7 of
  `F746` is set. It shows as a short streak of colors whose height on the screen is how much
  of the frame the game used. `01F8EC` toggles that bit when the game is paused and a button
  is pressed, but nothing calls it: the routine the play screen calls, `01F8EA`, is the `rts`
  just before it. Setting `F746` to `$80` by hand brings the meter back, and it works.

## Measuring

- `tools/harness/load.py` plays a stage with a bot on the profiling core and prints late
  frames and work per frame.
- `tools/harness/bot.py --core trace --prof FILE` records a profile, and `calltree.py` and
  `hot.py` read it.
- `tools/harness/work.py` gives the work in every frame of game on BlastEm, to within a
  scanline, and compares two ROMs frame for frame.
- `tools/harness/same.py` checks that two ROMs play the same game.
- Late frames are counted as video frames less the change in `A280`.
- PicoDrive, BlastEm and Genesis Plus GX agree on which frames are late in the opening
  demo to within a frame or two in several thousand.

## The game doesn't depend on its own speed

A copy of the game with a delay added to every frame (`tools/build_rom.py --slow`) runs
late far more often than the original, and still plays exactly the same game: started from
the same saved state and given the same buttons for the same frame of game, its memory
matches the original's after every frame, in five scenarios of up to 3,600 frames. The only
differences are the sound driver's state (`F800`-`FBFF`) and leftovers on the stack. The
sound driver runs every video frame whether or not the game finished one, which is how the
music keeps its tempo through slowdown.

This matters twice over. It means speeding the game's code up can't change how it plays,
only how often it's late. And it gives a strict test for every change: same state in, same
buttons, same memory out.

The ROM has very little room to spare: about 2.5 KB of unused bytes in five places, the
largest 1,268 bytes at `07FB0C`.
