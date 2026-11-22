# The space shooter (stage 6)

Read from `disasm/gunstar.dis` and `tools/peek.py`, with the profiles beside it, and checked by
playing the stage with the harness. The harness numbers it stage 5 (`A204` = 20). Scripts,
logs, profiles and screenshots are in `scratch/shooter/` (listed at the end). Cycle figures
are per finished frame of game. Each claim says whether it was checked against a run, read
from the code, or is a guess.

## 1. Summary

The space shooter is the worst stage for slowdown because it adds about 24,000 cycles of
fixed work a frame that the other stages don't have, on top of the usual players, shots,
objects, sprites and collisions. Three things make up that fixed work, and all three run on
every frame of the scrolling part:

- **The star field, 13,650 cycles.** Plane B holds a still picture of stars. The VDP is in
  per-line horizontal scroll mode, and the stage code at `0081AE` gives each of the 200
  visible lines (24 to 223) its own 16.16 position and speed, adds the speed to the position
  and writes the whole-pixel part into plane B's entry in the scroll table at `FFE400`. Lines
  move left at 16 different speeds from 1.25 to 5 pixels a frame, which makes the streaming
  stars. In the scrolling part there are no tile rewrites and no H-blank interrupt; the only DMA is
  the 1 KB scroll table, sent every frame. This is nearly all of `00391C`'s 14,000.
- **Plane A's scroll table, 3,230 cycles.** Because the VDP is in per-line mode, the engine's
  `00A434` writes plane A's one scroll value into all 224 lines every frame, where a
  full-screen stage writes one word.
- **The leading column, about 6,000 cycles.** The camera moves right at a quarter of a pixel
  a frame, and `00A37A` rebuilds and sends the column at the screen's right edge on every one
  of those frames. A new 16-pixel pair comes into view once every 64 frames and a new tile
  column once every 32. This is the finding in `background.md`, and it applies here more
  strongly than on any stage measured there.

The players fly ships, which cost about half what the players on foot do (7,900 for two
against 16,400 on the airship), because they don't probe the background. Their shots are the
same flame segments as on foot. The slowest stretches are waves of pods (kind `$4C4`, up to 8)
that fire ring-shaped bullets (kind `$4A8`, up to 14): about 20 single-sprite objects with
collision boxes, each costing roughly 1,500 (bullet) to 2,900 (pod) cycles a frame across the
walk, motion, collision lists, pair tests, handler and sprite building.

Of the candidates in section 6, three are specific to this stage and would keep the game's
memory the same: a cheaper star loop (about 4,200 a frame), skipping the plane A fill when its
value hasn't changed (about 3,100 on three frames in four), and the background note's 6.1
applied to the column (about 5,800 on 31 frames in 32). Together that's about 13,000 on most
frames of the scrolling part, 10% of a frame.

## 2. Routines

Costs from `scratch/prof/shooter_2p_flame` (2,043 game frames from about 15 s into the stage),
self time per finished frame, unless marked.

### Stage code

| Address | What it does | How often | Cost |
|---|---|---|---|
| `00391C` | Returns while paused. Otherwise jumps through the table at `003934` by `A204` / 2; entry 20 is `007A3A`. | once | 74 |
| `007A3A` | Calls the camera script `007A42`, then goes on to the star script `0080EA`. | once | 80 |
| `007A42` | The camera script: a jump through the 17-entry table at `007A50` by `A950` / 2. Only the first three phases were seen (below). | once | 209 |
| `007A72` | Camera phase 0, the opening. Until `A980` is set, sets plane A's X speed `A910` to minus a quarter of line 8's star speed (`AE80`) and subtracts the same amount from `A900`, so the camera stays where it is while things fixed in the world drift (see section 7). When `A980` is set, moves to phase 4: marks the players (`0041BE`), moves the drawing position `A920` back 64 pixels, sets the camera's X speed to `$4000` (a quarter pixel a frame) through `004188`, and sets the vertical bob's centre `A994` to `A924`. | once, first 10 s | small |
| `007AB2` | Camera phase 4, the scrolling part. Until `A900` reaches `$A80`, runs the vertical bob `007F54`. Then snaps the camera to `$A80`, sets `A920` to `$A40`, starts a loading job (list `009586`, through `002478`), sets `A958` to `$80` and stops the camera (`0041AC`). | once | about 135 |
| `007AE8` | Camera phase 8, the boss section. Waits for the loading jobs (`F720`) and for bit 7 of `A958` to clear, then scrolls again at the same speed to `$CC0`. The bots never got past the wait. | once | small |
| `007F54` | The vertical bob: moves the camera's Y between `A994` − 16 and `A994` + 16 with a speed from the 8-entry table at `007F8E` (an eighth to a half pixel a frame, slower near the ends), direction kept in `A98E`. Only `A914` is set; `A934` stays 0, so no rows are ever drawn. | once | about 135 |
| `0080EA` | The star script: a jump through the table at `0080F8` by `A952` / 2. Phases below. | once | 74 |
| `008106` | Star phase 0. While `A9CE` is positive, runs the star loop `0081AE`. When it goes negative (set elsewhere, not found), moves to phase 4 and sets `A98C` to 8. | once, first 4 s | |
| `00811C` + `008238` | Star phase 4, the jump to warp speed, 256 frames. Each frame adds a per-line acceleration (the 200 words at `008334`) to each line's speed, then updates the line as the plain loop does. At frames 16, 32 and 48 it queues a new set of star tiles (`008534`, one of four sources listed at `00854C`, through `001B86`), so the dots become streaks. | once, 4 s | 2,560 in `calm10` (part of the stretch) |
| `008140` + `008282` | Star phase 8, back to normal speed, 128 frames. Each frame picks one of 32 line groups from a shuffled table at `0082F4` (by `A000`, the frame count) and puts those lines' speeds back to their starting values, then updates every line. At frames 8, 16 and 24 it sends the star tiles back the other way. At the end it sets `A980`, which starts the camera. | once, 2 s | |
| `008160` | Star phase C, the rest of the stage. Runs the star loop until `A9C0` is set, then moves to phase `$10`. | once | |
| `008174` | Star phase `$10`. Was never reached. It clears `A95B` (plane B's scroll is no longer the stage's to fill), then waits for `A9C0` again and fixes plane B's scroll at (`$C00`, `$100`) with a full redraw of plane B (`009AD0`, `009B94`). | | |
| `0081AE` | **The star loop.** For each of the 200 lines: load its position (long, `AA60` up), add its speed (long, `AE60` up), store the position, and write the high word to plane B's entry for line 24 + n (`FFE462` + 4n). 68 cycles a line: `move.l` 12, `add.l` 14, `move.l` 12, `swap` 4, `move.w` 8, `addq` to the pointer 8, `dbra` 10. | once | **13,652** |
| `0081D0` | Sets up the star field: every position 0, and the speed of line n from the 16 longs at `0081F8` by (199 − n) & 15. Called when the stage starts (caller not found in the disassembly; it is reached through a table). | at the start | |

### Engine routines that cost more here

| Address | What it does here | Cost |
|---|---|---|
| `00A434` | The scroll table fill. Register 11 is 3 (per-line horizontal scroll) and bit 7 of `A95B` is set, so it writes −`A900` into plane A's entry for all 224 lines (`FFE400`, every 4 bytes, eight stores and a `lea` per turn of a 28-turn loop, at `00A512`-`00A538`). | 3,229 |
| `0097B4` → `009E30` | Plane A column build, 16 blocks of two tiles down the full 64 rows, at `A920` + `$180`, every frame while `A930` is nonzero. | 4,609 to 4,672 a call, every frame |
| `00984C` → `009EFC`, `009F8E`, `009E0A` | Gathers the 32 entries of the column at `A920` + `$180` that are in video memory and queues the DMA. | 1,079 + 226 |
| `0012F4` | Queues the scroll table's DMA: 512 words (1 KB) in per-line mode. | 406 (the transfer itself is charged mostly to `000D36`, and much too cheaply; see section 5) |

### The ships

Player 1 is kind `$3FC`, player 2 kind `$540` (both checked in runs). The handler table at
`00054C` sends `$3FC` to `01567C` and `$540` to `0163BA`.

| Address | What it does | Cost |
|---|---|---|
| `01567C` | Player 1's ship: weapon switch (`00F500`), the arena clamp `012BA0` (keeps the ship inside `A01E`-`A024`: X `$8F`-`$1B0`, Y from `$98`), the main step `0156A2`, then the invulnerability flicker `00F61A`. `0156A2` notes vitality changes for the status bar, handles a hit (bit 7 of byte `22`, `01572C`), item pick-ups (`015740`), and runs one of 14 states (table `0156F0`). The flying state calls the weapon routine `01776A`. | 3,437 a frame, of which `01776A` 2,030 |
| `0163BA` | Player 2's ship, laid out the same way with 9 states (table `016424`). Doesn't look at a hit flag (see section 7). Reads `A98C` in its first state (`016464`), probably to wait out the warp opening. | 3,801 a frame, of which `01776A` 2,251 |
| `00F0E2` | The player walk, as on foot. | 360 of its own; 7,935 with both ships |

No background probes (`01212A`), no pose routine `016BF6` and no `011560` run for the ships
(checked: none appear under `00F0E2` in the call tree). The shots are the same as on foot:
`018BE6` walks the 22 shot records and the flame segment handler `0196F4` runs 11.8 times a
frame at about 970 cycles, with the trail `01852C` (about 1,000 a player) and the muzzle flash
`018B3A` (345, twice a frame).

### The objects that matter

Kinds and what they are, from screenshots with the kinds marked (`scratch/shooter/worst54_marked.png`)
and a census of the pool (`census.py`, 70 s, a sample every 10 frames):

| Kind | Handler | What it is | Seen a frame | Drawn as | Collision roles (byte `21`) | Handler cost |
|---|---|---|---|---|---|---|
| `$4C4` | `04A080` | The pink pods carrying a soldier, which fire bullets | 3.5 (up to 12) | one 32x32 sprite | `$30`: enemy (box 1, list `B980`) and attack on players (box 2, list `BA40`) | 443 |
| `$4A8` | `04CB36` | The pods' ring-shaped bullets | 2.1 (up to 14) | one sprite, moved by its speed | `$10`: attack on players | 174 |
| `$4CC` | `04A73E` | Not identified | 1.1 | one sprite or hidden | `$30` or none | 451 |
| `$4D4` | `04A8AE` | Not identified | 1.0 | one sprite | `$20` | 355 |
| `$490` | `056C92` | Not identified | 0.6 | one sprite | `$10` or none | 303 |
| `$448` | `04B2DA` | Not identified | 0.6 | one sprite | `$20` | 324 |
| `$4A4` | `04AE88` | The large red craft (vitality 345) | 0.2 | four pieces | `$30` | about 340 |
| `$444` | `048D3C` | The stage's controller (never drawn) | 1 | | | 1,081 |
| `$100` | `0561F4` | Explosions | 0.7 | one sprite | | 125 |

Every enemy seen on this stage is a single sprite except `$4A4`. Handler costs are from the
main profile, cycles a call.

## 3. Data

### RAM

| RAM | Meaning |
|---|---|
| `A950` (word) | Camera script phase, steps of 4. 0 opening, 4 scrolling, 8 boss section (checked: 0 to 10 s, 4 to 71 s, 8 after, in `w1.log`). |
| `A952` (word) | Star script phase: 0, 4 (warp), 8 (slowing), C (normal), `$10`. Checked: 0 to 4 s, 4 to 8.5 s, 8 to 10.7 s, C after. |
| `A9CE` (word) | The star script's frame counter within phase 4 and 8; in phase 0 its sign starts the warp. |
| `A980` (byte) | Set by the star script when the warp ends; the camera script waits for it. (Other stages use it as a word for something else.) |
| `A98C` (word) | Set to 8 at the start of the warp and `$C` at its end; read by player 2's ship. |
| `A98E` (word) | The bob's direction, 0 or 4. |
| `A994`, `A9A4` (longs) | The bob's centre Y (`A994`, 1376 here), and a speed added to the bob's (`A9A4`, always 0 here). |
| `A9C0` (byte) | Ends star phase C, and ends phase `$10`'s wait. Who sets it wasn't found. |
| `A958` (byte) | Bit 7 set when the boss section starts; the camera waits for it to clear. |
| `AA60`-`AD7F` | The star positions, 200 longs (16.16), line 24 first. |
| `AE60`-`B17F` | The star speeds, 200 longs (16.16, negative: leftward). Line n starts with entry (199 − n) & 15 of the table at `0081F8`, so lines 16 apart share a speed. Line 8's speed (`AE80`) is read by the camera's opening phase. |
| `FFE400`-`FFE7FF` | The horizontal scroll table: for line n, plane A's word at `E400` + 4n and plane B's at `E402` + 4n. The star loop writes plane B's for lines 24-223; `00A434` writes plane A's for lines 0-223. Plane B's lines 0-23 (behind the status bar) are left alone. |
| `A01E`-`A024` | The ships' arena: X `$008F`-`$01B0`, Y top `$0098`, Y bottom `$0160` (checked). |

What the camera does in the scrolling part (checked over 3,500 frames in `w1.log`): `A900`
advances by `$4000` a frame (`A910` = `A930` = `$4000`); `A920` = `A900` − 64, so the column is
built at `A900` + 320, the first column off the screen's right edge; `A904` bobs between 1360
and 1392 while `A924` stays at 1376 and `A934` is 0; plane B stays at X 512, and `A918`, `A938`
are 0. `A95A` is 0, `A95B` is `$80`, register 11 is 3, `F74A` is 0 (no H-blank handler).

### ROM

| Address | What |
|---|---|
| `003934` | The stage table, 7 word offsets; stage 6's is `007A3A`. |
| `007A50` | The camera script's 17 phases. |
| `007F8E` | The bob's 8 speeds. |
| `0080F8` | The star script's 7 phases. |
| `0081F8` | The 16 starting star speeds, 16.16 longs: every quarter-pixel speed from 1.25 to 5 pixels a frame leftward, once each, in a shuffled order. |
| `0082F4` | 32 words, a shuffled order of the 32 line groups for slowing down. |
| `008334` | 200 words, each line's acceleration during the warp. |
| `00854C` | Four ROM addresses of star tiles for the warp's tile changes. |

## 4. A frame, step by step

In the scrolling part (camera phase 4, star phase C), in the order `01F566` runs things:

1. `01F6F6` moves objects; world-fixed ones are shifted left by the camera's coming movement,
   a whole pixel every fourth frame.
2. `00A630` adds `$4000` to `A900` and `A920`, and the bob's speed to `A904`.
3. `00B188`, the collision pass. On this stage the lists hold the two ships (roles `$C0`), the
   flame segments, the pods (`$30`), the bullets (`$10`) and a few others.
4. `00F0E2`, the two ships; `018BE6`, the shots.
5. `00391C` → `007A3A`: the camera script runs the bob (sets `A914`), then the star loop
   updates 200 lines and writes plane B's half of the scroll table.
6. `038882`, `0295D0`, then `01ABC8` with the stage's controller (`$444`) and the enemies.
7. `00A82A` status bars, `01F914` timers, `001C32` sprites.
8. `00A37A`: `00A434` writes plane A's half of the scroll table (224 stores), `00A53E` the
   vertical scroll (full-screen mode, 2 words), then the column at `A920` + `$180` is rebuilt
   into the RAM copy of plane A and its 32 visible entries queued for DMA.
9. `0012F4` queues the whole 1 KB scroll table and `00134A` the vertical scroll. The next
   vertical blank sends them, the column, the sprite table and the palette.

## 5. Where the time goes

### The frame, by part

Inclusive cycles per finished frame (`calltree.py`, so vertical blank interrupts that landed
inside a routine are counted in it). "Sound" is every call of the driver, so on late frames it
includes the second run. `worst` is the three worst seconds, 52-55 s
(`scratch/shooter/worst52`, 28, 27 and 26 late frames); `main` is the original profile;
`calm` is 10-15 s (`scratch/shooter/calm10`, no enemies yet, the opening messages on screen);
`ship` is the airship climb for comparison.

| | worst | main | calm | ship |
|---|---|---|---|---|
| Sound, all calls | 24,640 | 18,241 | 13,682 | 17,937 |
| Shots `018BE6` | 14,009 | 15,457 | 9,903 | 15,408 |
| Collisions `00B188` | 25,023 | 15,021 | 3,538 | 20,522 |
| Sprites `001C32` | 26,458 | 14,871 | 8,518 | 23,620 |
| Stage code `00391C` | 14,237 | 14,088 | 14,827 | 1,422 |
| Background `00A37A` | 14,047 | 12,889 | 9,081 | 8,970 |
| Objects `01ABC8` | 14,397 | 10,295 | 4,529 | 13,602 |
| Players `00F0E2` | 7,788 | 7,935 | 6,381 | 16,439 |
| Motion `01F6F6` | 4,744 | 3,394 | 1,688 | 3,503 |
| Status bar, layer clear, video update, pads | 7,489 | 7,384 | 7,139 | 7,408 |
| Everything, per finished frame | 157,193 | 125,068 | 88,716 | 135,000 |

In the worst stretch the sound driver ran 1.8 times per finished frame, at about 13,600 a
run. Taking the second runs out leaves about 146,000 cycles of work for a frame, 114% of
the 127,856 available, so the game finished only 99 frames in 180. Single frames ran to 129%
(`load.py`, from the brief).

The `calm` stretch also has `038882` at 5,691 a frame. It's the routine that runs the stage's
opening messages ("VARIABLE ENGINE OK" and so on); in the scrolling part it's under 200. That
stretch isn't late.

### The stage-specific work, self time

From `scratch/shooter/ranges.py`:

| | worst | main | calm |
|---|---|---|---|
| Star loop `0081AE` | 13,652 | 13,659 | 11,792 |
| Star warp loops `008238`-`008333` | 0 | 0 | 2,558 |
| Camera script and dispatch | 441 | 436 | 427 |
| Plane A scroll fill `00A434` | 3,229 | 3,264 | 3,251 |
| Column build `009E30` | 4,609 | 4,658 | 4,006 |
| Column gather and queue | 1,305 | 1,319 | 1,134 |
| Background dispatch, stubs, vertical scroll | 678 | 684 | 660 |
| Total | **23,914** | **24,020** | **23,828** |

The star loop is the same cost in every frame: 200 lines at 68 cycles (checked against the
per-instruction counts: 408,600 executions of each instruction in 2,043 frames). The column
build ran in every frame of every profile (2,043 calls in 2,043 frames).

### How much of the column work is needed

`scratch/shooter/coldiff.py` played 72 s and compared the RAM copy of plane A between finished
frames. The camera was moving in 3,072 of them. The drawing position crossed into a new
16-pixel pair in 49 frames (1.6%) and a new tile column in 97 (3.2%); the RAM copy changed in
44 frames, and in every one the change was in the newly built pair. (Eleven of the changes
showed up one frame after the crossing. Those were frames the game ran late: `A280` counts
a frame when its work starts, so the harness's snapshot caught the frame half done. They
aren't real changes without a crossing.) Nothing on this stage calls the block poke
`001AB8` (no calls in any profile), and `mapdiff.py` found the map data at `FF3000`-`FF7FFF`
unchanged during the whole scrolling part; it changed only at 72 s, when the boss section's
loading job ran.

The plane A scroll value, −`A900`, changes only when the camera crosses a whole pixel: once
every 4 frames in the scrolling part, and never while it's stopped.

### What the heavy stretches are made of

The work goes up with the number of objects in the pool (`loadkinds.py` and `analyze_lk.py`,
two 72 s runs, windows of 6 video frames, the scrolling part only):

| Records in the pool | Windows | Work a frame | Late frames a frame | Sprites in the table |
|---|---|---|---|---|
| 5-9 | 255 | 88% | 0.02 | 29 |
| 10-14 | 516 | 98% | 0.14 | 33 |
| 15-19 | 175 | 104% | 0.24 | 38 |
| 20-24 | 36 | 117% | 0.40 | 47 |
| 25-29 | 14 | 121% | 0.43 | 54 |

(This "work" counts everything that isn't the idle loop, including graphics loading jobs in
the background, so it reads a little high in stretches where those run.)

In the worst stretch there were 7.5 pods and 12 bullets a frame (handler calls in `worst52`),
28.6 single sprites, 38.9 objects through the collision list build, and 59 pair tests between
enemies and the players' shots, none of which hit anything. A least-squares fit of work
against the count of each kind was too noisy to use (some kinds came out negative), so the
costs below are added up from the parts, using the unit costs measured in `objects.md` and
`sprites.md` and this stage's counts:

- **A bullet (`$4A8`)**: walk about 185, motion about 120, list build about 400 (one role),
  handler 174, single sprite 466 (`001EE2`'s cost a call on this stage), tests against the two
  ships about 120: **about 1,450**.
- **A pod (`$4C4`)**: walk 185, motion 120, list build about 650 (two roles), handler 443,
  sprite 466, about 7 pair tests as an enemy against the ships and flame at about 75 each
  (530), and 2 as an attacker (120): **about 2,500 to 2,900**.

So a full wave (8 pods, 12 bullets) costs about 38,000 to 41,000 cycles, roughly the
difference between the calm and the worst stretch. Estimates, not measured per object.

The players' flame segments make the pods dearer: every enemy in list `B980` is tested against
every collision-active flame segment (`00B532`, 71 cycles a pair). In `main` the fourth
comparison (the enemy's top against the shot's bottom) rejected 99.7% of the pairs that got
that far, and only 32 pairs in 2,043 frames were hits. The bots don't aim, so enemies live
longer than they would against a human, and the counts above are probably on the high side.

### DMA

The profiling core charges little for DMA. What this stage sends every frame: the whole scroll
table (1 KB, against 4 bytes on a full-screen stage), the column (64 bytes), the sprite table
(640 bytes) and palette (128 bytes), and player tiles. Going by the background note's figure
of about 205 bytes a line in vertical blank, the scroll table alone holds the 68000 off the
bus for about 5 lines, about 2,400 cycles, that the profiles don't show. `work.py` on BlastEm
is the measure to trust for anything that changes these transfers.

## 6. What could be made faster

All of these keep the game's memory the same after every frame, so `tools/harness/same.py`
is the proof for each. Savings are for the scrolling part. None has been built.

### 6.1 The star loop by speed group (`0081AE`)

**Change.** In the phases that run `0081AE` (star phases 0 and C), lines 16 apart always have
the same speed. Loop over the 16 speed groups instead of the 200 lines: load the group's speed
into a register once, then for each of its 12 or 13 lines add it straight into the position
in memory (`add.l d7,d16(a1)`, 24 cycles) and copy the position's high word into the table
(`move.w d16(a1),d16(a3)`, 20), with the lines unrolled and 64 bytes apart in both arrays.

**Saving.** 44 cycles a line plus about 38 a group: 8 × 610 + 8 × 566 + about 50 = about
9,460, against 13,652. **About 4,190 cycles on every frame** of the scrolling part and the
first 4 s. Worked out from instruction timings (bus accesses times 4); the current loop's
timings match the profile exactly.

**Why it's the same.** The results are the same additions on the same values; only the order
in which the 400 stores land within the frame changes, and nothing reads the positions, speeds
or table between the star loop and the next vertical blank's DMA (no H-blank handler on this
stage; the camera reads line 8's speed before the star loop, as now). The condition it relies
on is that the speeds repeat every 16 lines whenever `0081AE` runs. From the code: `0081D0`
sets them that way; the warp (phase 4) breaks it; the slowing phase 8 puts back every line's
starting speed, because over its 128 frames the frame count `A000` steps through all 32 line
groups twice; and nothing else writes `AE60`-`B17F` that a search for the addresses found.
Checked: `periodic.py` tested every video frame of two 110 s runs, and the speeds repeated in
every frame of phases 0 and C (6,216 frames each); in phase 8 they did after its 62nd frame.

**What could go wrong.** A writer of the speeds that the address search missed (code using a
register to reach them), or a way into phase C that skips phase 8 (a continue or restart that
doesn't go back through `0081D0`). A cautious version could check one line per group per frame
against its group's speed and fall back to the line-by-line loop; that costs about 1,000 of
the saving. ROM: about 150 bytes, so it has to go in free space with a jump from `0081AE`.

**Fallback without the condition.** Unroll the existing loop 8 times, writing the table with
displacements (`move.w d1,d16(a3)`, 12, instead of `move.w d1,(a3)` and `addq`, 16) and one
`lea` per 8 lines: 56.25 a line, **about 2,400 saved**, about 110 bytes, and nothing assumed.

### 6.2 Don't refill plane A's scroll lines when the value hasn't changed (`00A4F2`-`00A53A`)

**Change.** Remember the last value written in per-line mode (and the mode, the table pointer
`F710` and the flags `A95A`/`A95B` it was written under); when they're all the same, skip the
224 stores.

**Saving.** About 3,150 cycles on the three frames in four when `A900` doesn't cross a pixel,
nothing on the fourth, and all of it on every frame while the camera is still (the boss
section). About 2,350 averaged over the scrolling part.

**What could go wrong.** Other code writes this table: stage code for other stages and screens
(`0054EC`, `006EF4`, `01C2D0`, `01D0F4`, `01D4E6`, `01D91A`, `01E43A`, `02361C`, through `F710`
at `004510`, `00453A`, `006A20`, and the clear at `002D98`). If any of them writes plane A's
entries between two fills, the skip would leave its values in place. The simplest safe form
is to allow the skip only while `A204` is 20 and to forget the remembered value whenever the
stage starts. None of those writers was seen to run on this stage, but the boss section wasn't
reached. Needs a few bytes of free RAM. The frames where the value changes stay as slow as
they are now.

### 6.3 Build and send the column only when it's new (`background.md` 6.1, here)

**Change.** As described in `background.md` 6.1: rebuild the column pair only when the
16-pixel pair at `A920` + `$180` changes (or `A924` / 32 changes), and queue the column's DMA
only when the tile column changes.

**Saving.** Build 4,609 × 63/64, gather and queue 1,305 × 31/32, about 110 a transfer in
`000D36`, less about 100 for the checks: **about 5,800 cycles on 31 frames in 32**, about
5,650 averaged. Counts from `coldiff.py` (above). Some DMA time saved on hardware that the
profile doesn't show (64 bytes, well under a line).

**What could go wrong here.** On this stage the column is built at the screen's right edge,
not 64 pixels beyond it as on other stages (because the script moves `A920` back 64 pixels
when the scrolling starts), so there's no slack: the build and the transfer have to happen in
the same frame as the crossing, as they do now. The map data changes at the boss section's
loading job; the camera has stopped by then and `A920` jumps back 64 pixels, so the remembered
pair would differ anyway, but the remembered keys should still be thrown away when a loading
job writes map data. No block pokes run on this stage.

### 6.4 The general candidates, as they come out on this stage

These are in the other notes and `optimization-plan.md`. Re-estimated with this stage's counts
in the worst stretch:

| Plan # | Change | Here | How |
|---|---|---|---|
| 7 | Collision list build rewrite | about 2,600 | 74 a role (`objects.md` 6.1), about 35 roles a frame |
| 9 | Single sprites inside the dispatch loop | about 2,100 | 73 a sprite (`sprites.md` 4), 28.6 a frame |
| 6 | Sprite layers | 1,300 to 2,100 | as on every stage |
| 4, 13, 10 | Flame segment handler, flicker phase, flame trail | about 2,150, 480, 800 | as the airship, scaled to 10.6 segments |
| 8 | Unroll the pool walk | 960 | every frame |
| 2, 3, 11, 14 | Sound | 4,300 to 5,200 | the driver costs the same here (about 13,600 a run) |

That's about 15,000 more.

### Adding it up

The worst stretch needs about 18,000 cycles a frame on average to stop running late, and its
worst frames about 37,000. 6.1 to 6.3 give about 13,000 on three frames in four, about 10,000 on
the frames where the camera crosses a pixel, and about 4,200 on the one frame in 32 where it
also crosses a tile column; the general candidates about 15,000. That
would bring the worst stretch's average to about 93% of a frame. The heaviest frames would
probably still run late, most of all when they fall on a pixel or column crossing.

### Looked at and not recommended

- **Folding plane A's fill into the star loop** (writing each line's two words as one long).
  The fill takes `A900` at the end of the frame and the star loop runs in the middle, so it
  would only be the same if nothing moves the camera in between, which wasn't proven. It saves
  less than 6.1 plus 6.2.
- **`movem` batches in the star loop.** About 52 a line; 6.1 is cheaper.
- **Sending only 448 words of the scroll table** (`background.md` 6.6): about 300 cycles on
  hardware, leaves unused video memory different. Small.
- **The order of the box comparisons in `00B532`.** On this stage the fourth comparison does
  nearly all the rejecting, but that comes from where the bots put their ships; it would be
  different for a human.

## 7. Possible bugs and oddities

**Player 2's ship can't be hurt by enemy attacks.** In the pass where enemy attacks are tested
against the players (`00B3F8`), a hit on a record whose kind is `$540` (player 2's ship)
skips the vitality loss: the test at `00B50E` branches to `00B528`. That branch also goes back
into the inner loop (the next attacker) where every other case leaves for the next player
(`00B52C`), so in a frame where player 2's ship overlaps several attacks, all of them are
marked as having hit (bit 4 of their byte `22`), where a normal player takes only the first.
Player 2's handler `0163BA` doesn't look at its own hit flag either. Checked:
`p2hits.py`, 70 s without topping up vitality, player 1 lost 147 vitality and player 2 none,
though player 2's hit flag was set in 11 frames. The explicit test for `$540` looks
deliberate; whether the second player is meant to be immune in the shooter, and what
the extra hit marks do to the bullets (probably they vanish), weren't checked.

**The camera's opening "wind".** In camera phase 0 (`007A72`) the script sets plane A's X speed
to minus a quarter of star line 8's speed and subtracts the same from `A900`. `00A630` adds it
back next frame, so the camera doesn't move, but `01F6F6` shifts world-fixed objects by the
camera's coming movement, so they drift left with the stars. Checked: `A900` held at
`$077F2000` with `A910` = `$E000` for the first 4 s. Deliberate, as far as can be told; it ties
the camera to the star table, which any change to the star loop has to keep (6.1 does).

**Star phase `$10` may leave plane A's scroll unfilled.** When it starts, `008168` clears
`A95B` and nothing changes register 11, so the VDP stays in per-line mode with neither plane's
"stage fills it" bit set. `00A434` then fills plane B's lines and never plane A's (the oddity
noted in `background.md`), so plane A's 224 entries keep their last values. If the camera
moved horizontally after that, plane A wouldn't follow. Read from the code; the phase was never
reached, so whether it matters is unknown.

Things checked and found to be fine: the star tiles sent during the warp go 1, 2, 3 and back
2, 1, 0, which is symmetrical even though each phase's counter starts at 1; the bob keeps the
visible part of plane A inside its 32 rows of video memory (200 lines plus 32 of bob is under
256); plane B's lines 0-23 are behind the status bar.

## 8. Open questions

- The boss. The bots can't beat it, so camera phase 8 onward and star phase `$10` weren't run,
  and nothing past 100 s was profiled. Who sets `A9C0` and `A958`, and what the 14 later camera
  phases do, are unknown.
- Who sets `A9CE` negative to start the warp.
- Whether anything writes the star speeds (`AE60`-`B17F`) other than `0081D0`, `008238` and
  `008282`. Only absolute addresses were searched. This is the condition 6.1 rests on.
- What the hscroll and column DMAs cost on hardware. Needs `work.py` on BlastEm.
- The per-object figures in section 5 are added up from unit costs measured elsewhere, not
  measured per object here.
- Why the second player's ship is immune, and whether the extra hit marks change anything
  visible.
- What `038882` (the opening messages) does in detail; it's 5,700 a frame while the messages
  are up, but that stretch isn't late.

## Scripts and files in `scratch/shooter/`

| File | What it does |
|---|---|
| `watch.py` | Logs, every video frame, the stage's phase words, scroll RAM, the kinds in the pool and checks on the star field (`w1.log`, 100 s, with screenshots). |
| `ranges.py` | Self cycles per finished frame in address ranges from a profile. |
| `coldiff.py` | Which entries of plane A's RAM copy change each finished frame, against column crossings. |
| `mapdiff.py` | Changes in the map data `FF3000`-`FF7FFF` each finished frame. |
| `periodic.py` | Whether the star speeds repeat every 16 lines, by star phase, every frame. |
| `census.py` | Per kind: how often seen, flags, collision roles, sprite pieces, vitality. |
| `loadkinds.py`, `analyze_lk.py` | Work per frame on the profiling core with the pool's kinds; tables of work by pool size and a (noisy) fit. Logs `lk1.log`, `lk2.log`. |
| `players.py`, `p2hits.py` | The ships' records every 5 s with screenshots; and the hit and damage count per player. |
| `worst52.prof`, `heavy53.prof`, `calm10.prof` | Profiles of 52-55 s, 53-59 s and 10-15 s (`bot.py 5 ... --core trace --players 2 --weapon flame --window A:B`, default style). |
| `worst54_marked.png`, `sheet1.png`, `psheet.png` | Screenshots. |
