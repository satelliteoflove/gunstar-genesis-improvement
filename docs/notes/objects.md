# Objects, spawning and collisions

Read from the disassembly with the profiles in `scratch/prof/` beside it, and checked by
running the game with the scripts in `scratch/objects/` (each has a docstring). Figures are
cycles per finished frame of game unless they say otherwise. "Probably" marks anything not
confirmed.

## 1. Summary

Everything in a stage other than the players and their shots is a 96-byte (`$60`) record:
enemies, enemy shots, explosions, debris, items, platforms, and invisible controllers that
run a stage's events. There are 64 records in a pool from `C800` to `E000`, plus a special
one at `A800` that a stage uses for its controller (and probably for some bosses). Each frame `01ABC8` walks the
pool in address order and calls each live record's handler, chosen by the kind word at
offset 0. A handler is a small state machine on the word at offset 4. Records are created by
searching a fixed band of the pool for a free one; there is no free list. New enemies come
from three places: a short per-stage list read as the camera moves right (`01ACF0`),
controller objects that release waves (the jungle's soldiers, for example), and other
objects (shots, explosions, the parts of a dying enemy).

The overview lists three of these routines under other names. **`00B188` is the
collision system**, not background scrolling: it sorts every
drawable object into eight lists by the role bits in byte `$21` and runs four box-overlap
passes between pairs of lists. **`01F6F6` is the motion step**: it adds each object's
velocity to its position and moves world-fixed objects with the camera. And **`00A37A` is
not collision detection**: it writes the scroll tables and streams background tiles, so it
belongs with the background notes. Both `00B188` and `01F6F6` work from the previous frame's
draw list.

In the heaviest profile (`ship_2p_flame`) the object system as a whole costs about 37,600
cycles a frame: 20,500 for collisions, 13,600 for the walk and the handlers, 3,500 for
motion. That's 30% of a frame, before drawing. No single part of it is wasteful enough to
fix the slowdown alone. The candidates in section 6 add up to roughly 3,000 to 3,500 cycles
a frame in the heavy stretch.

## 2. Routines

Cycles are from `ship_2p_flame` (S) and `jungle_2p_flame` (J) unless marked.

| Address | What it does | Runs | Cost |
|---|---|---|---|
| `01ABC8` | The walk: spawner, then `A800`, then the 64 records in order | once a frame | own code 6,162 (S), 4,823 (J); with handlers 13,600 (S), 7,460 (J) |
| `01ACF0` | The spawner: creates objects from the stage's spawn list as the camera moves right | once a frame, from `01ABC8` | 162 |
| `01AD32` | Creates one spawn-list entry: finds a record in the entry's slot range, clears it, fills in kind, parameter and position | per spawn | small |
| `01AD86` | Finds a free record between `A5` and `A0` (the first one is always tested); Z set if found | per spawn | small |
| `01AD9A` | Looks for a kind-`D8` record to replace when the range is full; see section 7 | per failed spawn | small |
| `01ADB0` | Clears a record: 96 bytes of zero, 24 long writes | per deletion | 384 a call |
| `01ABAC` | Allocator: first free record in `C800`-`C980` (4 records) | on demand | |
| `0560DA` / `0560DE` | Allocator: first free record from `C980` (or from `A0`) up to `E000` | on demand | |
| `032288` | Allocator: first free record from `A0` up to `CE00` (used for soldiers) | on demand | |
| `055F6A` | Allocator: first free record in `CE00`-`D400` (16 records; enemy shots) | on demand | |
| `055FC0` | Allocator: first free record in `D400`-`DE80` (28 records; explosions), written out as 28 unrolled tests | on demand | 149 a call (J) |
| `0560A0`, `0560B4` | Entry points partway into `055FC0`'s unrolled tests, for the last few records of a band | on demand | |
| `055F84` | As `055FC0`, but if the band is full it clears the first kind `100` or `104` explosion and uses that | on demand | |
| `00B188` | Collisions: builds the lists (`00B1A6`, `00B250`), then pass 3, pass 1, pass 2, pass 4 | once a frame | 20,500 (S), 8,900 (J) |
| `00B250` / `00B260` | List build: for the players, `A800` and every draw-list entry, sorts by role bits and computes boxes in screen coordinates | once a frame | 9,600 (S), 5,900 (J) |
| `00B60E` | Pass 3: role A1 against role B0 (grabbing and throwing) | once a frame | 66 |
| `00B3F8` | Pass 1: role A7 against role B4 (things that hurt the players; pickups) | once a frame | 435 (S), 119 (J) |
| `00B532` | Pass 2: role A5 against role B6 (players' shots and bodies hurting enemies) | once a frame | 3,391 (S), 2,140 (J) |
| `00B6FA` | Pass 4: role A3 against role B2 (standing on solid objects) | once a frame | 6,472 (S), 66 (J) |
| `00B764` | Pass 4: picks the A object's box by word `$44` (0: its own box; 4: `012558`, the players) | per A3 object | |
| `00B78C` / `00B7A0` | Pass 4: pushes the A object out of a platform and carries it with the platform's velocity | per contact | about 415 a contact (S) |
| `01F6F6` | Motion: adds velocity to position and subtracts camera movement, for the players, `A800` and last frame's draw list | once a frame | 3,503 (S), 2,994 (J), 4,401 (`mine_2p_flame`) |
| `01F862` | Motion for a player, with its velocity clamped by `A978`/`A97C` | twice a frame | |
| `00B94A` | Background test at a point, keeping `D0`, `D1`, `A0`: saves them, calls `00B95A`, restores | 10 to 14 a frame | 277 a call, 106 of it the wrapper |
| `00B95A` | Background test: the collision type of the map tile under screen point (`D0`, `D1`), in `D2` | via `00B94A` and directly | 171 a call |
| `00BA4C`, `00BAA4`, `00BAFC`, `00BB34` | Background tests that keep only some tile types; mostly used by the players | | |
| `029B7E` | Keep a walker on the ground: tests the background at its feet (two or three points) and moves it up or down 8 pixels or along a slope | per walking enemy | 945 to 1,000 a call |
| `029A40`, `029AA0`, `029AA2` | Wall tests to either side (two points each) | per walking enemy | 760 a call |
| `029AF0`, `029C48` | Ceiling tests (three points) | | 970 to 1,000 a call |
| `029E9C` | Choose which player to chase (switches every 1,024 frames, skips a dead or invisible one) | per enemy that aims | 164 |
| `029F04` | Choose a player by the record's address (odd and even slots go after different players) | | |
| `029F7A` | Nearest player by x: returns the distance in `D0`, signed in `D1`, the y difference in `D5`, the player in `A0` | | 150 to 330 |
| `02A6A8` | Aim at the chosen player and pick the sprite frame for that direction (calls `003202`) | | about 600 |
| `003202` | Angle from (`D0`, `D1`) by one `divu` and a 256-entry table at `003326`; result in `D2` | 3.5 a frame (S) | 269 a call |
| `02A22E`, `02A240`, `02A252` | Round an angle to 8, 16 or 32 directions | | 64 |
| `02AAE2` | Death of a soldier-type enemy: turns the record into one of the dying kinds `054`, `070`, `074`, `07C`, picked from the random seed `FF08` (read, not stepped) | per death | |
| `0035D6` | Adds `D0` to the score (BCD) of the player or players credited in byte `$23` bits 7 and 6 | per kill | |
| `003630` | The random number generator (steps `FF08`) | many handlers call it | 148 |
| `0561F4` | Handler for kinds `0F8` and `100` (and called by others): plays an animation script from `$48` (duration, attribute word, two frame words) and deletes the record at the end | per explosion | 118 a call |
| `00391C` | The stage's script, chosen by stage (`A204`): camera limits and stage events | once a frame | 1,420 (S), 870 (J) |
| `0295D0` | Adjusts the difficulty level `A20C` toward a target set by the players' combined vitality, and sets `80C0` from it | once a frame | 396 |
| `038882` | Copies the pads into `80E0`/`80E2` and runs a small state machine on `80C2` that is idle in play (probably demo input playback; not read further) | once a frame | 194 |
| `00A37A` | Not collisions: writes the horizontal and vertical scroll buffers (`00A434`, `00A53E`) and, when the camera has crossed a tile boundary, streams map rows and columns (`009790`, `0097B4`, `0097D8`, `0097F4` and the routines they jump to) | once a frame | 9,000 (S), 1,480 (J) |

The handlers themselves are in section 5.

## 3. Data

### The record

Offsets in hex. "Verified" means read in the code that uses it and seen in a running game.

| Offset | Size | Meaning |
|---|---|---|
| `00` | word | Kind: the byte offset of the handler in the table at `00054C`, so always a multiple of 4. 0 is a free record. A handler can change its own kind, which takes effect next frame (a soldier becomes a dying soldier, an enemy shot becomes an explosion). Verified. |
| `02` | byte | Flags. Bit 7: draw it. Bit 6: drawn from a sprite list (`001F50`), otherwise as one sprite (`001EE2`). Bit 5: advance its animation in `001DE4` before drawing. Bit 4: delete it after its handler. Bit 3: add the x velocity each frame. Bit 2: add the y velocity. Bit 1: delete it when it's outside the box around the screen. Bit 0: it's fixed to the world, so it moves when the camera does. Verified (`01ABC8`, `01F6F6`, `001C32`). |
| `03` | byte | Bit 7: draw it without the vertical offset `A012`. Bit 6 is used by the player-shot allocator (`018A24`). Others not determined. |
| `04` | word | State: the handler's state number, usually 0 for "set up on the first frame". Verified for many handlers. |
| `06` | word | Parameter: from the spawn list, or set by whatever created it (a variant, a direction). Verified at `01AD58`. |
| `08` | long | For a sprite-list object, the address of the current frame. For a single sprite, `08` is the sprite size, `0A` and `0B` the x and y offsets. Verified in `001EE2`/`001F50`. |
| `0C` | word | Animation timer (`001DE4`). |
| `0E` | word | Sprite attribute word: priority, palette, vertical flip (bit 12), horizontal flip (bit 11), tile. Most handlers OR in `808A`. The flip bits also mirror the collision boxes. Verified. |
| `10` | long | X, 16.16 fixed point, in screen terms with `$80` at the left edge of the screen. Verified (`01AD5E`: world x less camera x plus `$80`). |
| `14` | long | Y, the same, `$80` at the top. |
| `18` | long | X velocity, 16.16. Verified (`01F6F6`). |
| `1C` | long | Y velocity. Many handlers add gravity to it (`$4000` a frame for debris). |
| `20` | byte | Sprite layer times 4 (0 to 252). Verified. |
| `21` | byte | Collision roles, see below. Verified. |
| `22` | byte | Collision results for this frame, one bit for each role that touched something (below). Set by `00B188`, read by the handler, cleared by `01ABC8` after the handler and by `00B260` before the passes. Verified. |
| `23` | byte | Collision options. Bits 7 and 6: the player to credit (`0035D6` adds score to player 1 for bit 7, player 2 for bit 6); a shot carries its owner's bit and passes it to what it hits. Bit 5: passed to the other party's bit 4 on a hit; bit 4 is what a handler sees (031488 uses it to choose how to die). Bit 3: on a B4 object such as an item, "touch only" (see pass 1). Bit 2: can't be hit (passes 2 and 3 skip an A object with it; pass 1 checks it once a pair overlaps). Partly verified. |
| `24` | word | Vitality. A hit subtracts the other party's `26`. Negative means dead; the handler notices on its next run. Verified. |
| `26` | word | Damage this object does when it hits. 0 for items. Verified. |
| `28`-`2B` | 4 bytes | Box A, the "receiving" box: top, bottom, left, right, signed offsets from (x, y). Verified. |
| `2C`-`2F` | 4 bytes | Box B, the "hitting" box: the same layout. Verified. |
| `30`-`36` | 4 words | Box A in screen coordinates: top, bottom, left, right, mirrored for the flip bits. Written by `00B260`. Verified. |
| `38`-`3E` | 4 words | Box B in screen coordinates. Verified. |
| `40` | word | On the B side of a hit, the record it touched. Handlers also use it for their own purposes. |
| `42` | word | On the A side of a hit, the record that touched it (a player's record, if it was grabbed). Verified. |
| `44` | word | Pass 4: which box to stand with. 0 uses box A; 4 calls `012558` (the players). |
| `46` | byte | On a platform (B2): which sides are solid. Bit 0 top, bit 1 bottom, bits 2 and 3 the sides, bit 7 no 8-pixel margin. Partly verified. |
| `47` | byte | Platform contact results (which side touched), set by pass 4, cleared by `01ABC8` and by `01F862` for players. |
| `48`-`5F` | | The handler's own: animation script pointer (`48`), timers, links to parent or child records (`58`, `5C`). |

Positions are screen-relative, not world-relative. Every object that is fixed to the world is
moved by the camera's movement each frame (bit 0 of byte 2), which is why the x of a
motionless explosion goes down by one each frame while the camera scrolls right.

### Collision roles, byte `$21`

The odd bits put an object on the receiving side (A, box A), the even bits on the hitting side
(B, box B). Each pass tests one A list against one B list:

| Pass | A role | B role | Lists | Seen in play |
|---|---|---|---|---|
| 3 (`00B60E`) | bit 1 | bit 0 | `BC80`, `BD40` | Enemies and players are A1. A player is B0 while grabbing. A grabbed enemy gets `$22` bit 1 and `$42` = the player. |
| 1 (`00B3F8`) | bit 7 | bit 4 | `B800`, `BA40` | Players are A7. Enemy shots (`090`, `1A0`, `220`) are B4. Items (`058`-`06C`) are B4 with no damage. |
| 2 (`00B532`) | bit 5 | bit 6 | `B980`, `B8C0` | Enemies are A5. Players' shots (`178`) and the players' own bodies are B6. |
| 4 (`00B6FA`) | bit 3 | bit 2 | `BB00`, `BBC0` | Players and walking enemies are A3. The airship's girders (`290`) are B2. |

So a typical enemy has `$21` = `$2A` (A5, A3, A1), an enemy shot `$10`, a player shot `$40`, a
player `$CA` (A7, B6, A3, A1). Enemy shots (`090`) switch their B4 bit on and off: a shot is
only active on alternate frames, chosen by bit 5 of its record address and the frame counter,
so only about half of them are tested in any frame. The tally is in
`scratch/objects/roles.py`.

`$22` gets the bit of the role that touched: bit 7 an A7 was hurt, bit 4 a B4 hit something,
bit 5 an A5 was hurt, bit 6 a B6 hit something, and so on.

The list counts go to `F734` (bit 7), `F736` (6), `F738` (5), `F73A` (4), `F73C` (3), `F73E`
(2), `F740` (1), `F742` (0). Each list has room for 96 entries; there can be at most 89
objects (two players, `A800`, 22 player shots and 64 pool records), so they can't overflow.

### The handler table and kinds

`00054C` holds 409 long addresses (kinds `000` to `660`), 370 of them different. Kinds `000`,
`004`, `010`, `118`, `120`, `1C4`, `36C`, `370`, `3F4`, `3F8` and `544` point at `000BB0`, a bare
`rts`. Kind `010` is used in play as an inert part of something bigger: the mine carts under
the mine's soldiers are kind `010` records that the soldier moves. The whole table is in
`scratch/objects/kinds.txt`.

Handlers use the state word at `04` in one of three ways: "0 means set up, anything else means
run" (`0561F4`); a table of long addresses indexed by the state, which steps by 4 (`031488`,
`01A2A2`, `031F3A`); or a table of word offsets indexed by half the state (`00650E`). Some
handlers dispatch again on `06` (the spawn parameter) to choose a pattern (`031F3A`).

Kinds identified so far, by reading the handler and finding the object on screen
(`scratch/objects/where.py` writes each record's kind on a screenshot). Cost is the handler
alone, per object per frame, averaged over every profile it appears in.

| Kind | Handler | What it is | Handler cost |
|---|---|---|---|
| `008`, `00C` | `00F158` | Players 1 and 2 (records at `A400`, `A600`) | (players' notes) |
| `3EC`, `3F0` | | Players in the mine cart (stage 1) | |
| `178`, `374`, `430` | | Players' shots, in their own pool `BFC0`-`C800` (22 records, walked by `018BE6`) | (players' notes) |
| `010` | `000BB0` | Inert part, moved by its owner (mine carts) | 16 |
| `048` | `02AECE` | Running soldier (jungle, stage 3). Steps the random number generator every frame, tests the background four or five times a frame | 2,410 |
| `054`, `070`, `074`, `07C` | `057574`, `057632`, `0576F4`, `057872` | A soldier dying: falls or flies off, giving off explosions (`054` makes 4, one every 4 frames; `070` makes 12) | 195 to 386 |
| `058`-`06C` | `01A2A2` | Weapon items: fall, land, sit on the floor | 1,490 |
| `088` | `037858` | Red helicopter drone (jungle) | 375 |
| `08C` | `05798C` | Burst: on its one frame it creates a fan of `104` fireballs (7 in `dice_2p_chaser`) and deletes itself | 3,148 on that frame |
| `090` | `056B36` | Enemy shot (the blue laser bolts). Damage 3, tests the background, turns into a `100` explosion when it hits | 295 |
| `0A4`, `0A8` | `05684E` | Attached part that follows a parent record and checks the parent still points back at it | 190 |
| `0B4` | `037DC2` | The jungle's tree house (vitality 480) | 211 |
| `0B8` | `056946` | Short-lived effect near the tree house's soldiers (probably muzzle flash) | 146 |
| `0BC` | `0381B2` | Small figure in the tree house (probably its gunner) | 132 |
| `0C4` | `02A3C4` | Soldiers on the tree house | 309 |
| `0CC`, `0C8` | `0568CA`, `0568DE` | Timed effect that deletes itself | 110 |
| `0D4` | `057A4C` | Not identified (dice stage) | 653 |
| `0D8` | `056130` | Same handler as `050`. The spawner may replace it when a slot range is full (section 7) | |
| `0F8`, `100` | `0561F4` | Explosion: an animation script, about 27 frames, then deletes itself | 118 |
| `0FC`, `104` | `0561D8` | Falling fireball or debris: the same with gravity | 154 |
| `110`, `114` | `02A918`, `02ABBA` | `110`: an enemy killed with `$23` bit 4 set (probably knocked flying). `114`: an enemy a player has grabbed (made by `02AB78`) | |
| `144` | `01A64C` | Spawn-list item, probably the container items drop from | 350 |
| `1A0` | `056B2A` | Enemy shot in the mine (same code as `090`) | 343 |
| `1A8`, `1AC` | `031F3A` | Jungle soldier generator, in `A800`: releases waves of `048` soldiers through `032316`/`032376` | 424 |
| `1C8` | `0332B8` | Mine controller, off screen at (-128, -128) | 224 |
| `1CC` | `033ABA` | Soldier riding a mine cart, on floor and ceiling rails | 808 |
| `1D4` | `034814` | Mine enemy approaching from off screen (not seen in view) | 294 |
| `1DC`, `1E4` | `0561CC`, `0562E6` | Explosion variants (the mine's) | 172 |
| `1F0` | `01A946` | Orange flying bomb in the mine; A7 and A5, so both sides can hurt it | 368 |
| `1F8` | `02D40E` | In `A800` on the jungle stage; not identified | 2,924 |
| `21C`, `220` | `0574C0`, `05631E` | Debris, and shots (B4) from the `228` turret | 118, 230 |
| `228` | `03518A` | Mine turret (vitality 150) | 497 |
| `290` | `00650E` | The airship's girders, which scroll down past the player (B2, platforms); always 8 | 250 |
| `2A0` | `058366` | Spawn-list object in the jungle, not identified | 96 |
| `2A4` | `033004` | Airship controller, in `A800` | 329 |
| `37C` | `031488` | Armored soldier standing on a girder (airship). Aims at a player every frame with `02A6A8` | 1,075 |

### The spawn list

`A20E` points into a list of long pointers, one per spawn, in order of x. Each pointer is to a
12-byte entry of six words: world x, world y, kind, parameter (copied to `06`), and the first
and last address of the slot range to put it in. `01ACDE` sets `A20E` from a table at
`01ADE2` indexed by the stage (`A204`), and some stage scripts set it directly (`0039F6`,
`003B0C`, `0046AA`, `0057C8`, `006C0A` and others). A list ends with an entry whose x is
`$7FFF`.

Each frame `01ACF0` (skipped when `A958` bit 6 or bit 5 is set, or `A910` is negative) takes
every entry whose x is no more than 320 pixels past the camera's x (`A900` + `$140`), creates
it with `01AD32`, and moves on, as many as qualify. Spawns only happen as the camera moves
right; y plays no part in the trigger. The lists are short: 28 entries for the jungle
(`01AE0A`), 10 for the airship's list at `01AFE6`, none at all for `01AFDE`. Most enemies come
from controllers instead.

Slot ranges seen: `C800`-`C980` (items), `C980` alone, `C9E0` alone, `CB00`-`CE00`,
`CB00`-`DE80`, `CE60`-`D400`, `D400`-`DE80`, `DE80` alone, `DFA0` alone, and `A800` alone. A range
whose two ends are equal means that one record.

### Bands of the pool

Allocation isn't enforced, but each allocator searches its own stretch of the pool, which
divides it in practice:

| Band | Records | Allocator | What goes there |
|---|---|---|---|
| `C800`-`C980` | 4 | `01ABAC` | Items and their containers |
| `C980`-`CE00` | 12 | `0560DA`, `032288` (from a given start), spawns | Enemies |
| `CE00`-`D400` | 16 | `055F6A` | Enemy shots |
| `D400`-`DE80` | 28 | `055FC0`, `055F84` | Explosions and debris |
| `DE80`-`E000` | 4 | spawns with fixed slots, `0560B4` | Special objects |

The spawn ranges overlap these (`CB00`-`DE80` reaches into the explosion band), and `0560DA`
searches everything from `C980` up.

## 4. A frame, step by step

The order inside the play screen's handler `01F566`, for the parts that matter here:

1. `01F6F6`, motion. For each player (through `01F862`, which also clears its `$47`), `A800`,
   and every record in **last frame's** draw list (`ED00`, `F75A` entries): if byte 2 bit 3 is
   set, add `18` to `10`; if bit 2, add `1C` to `14`; if bit 0 and the camera moved, subtract
   the camera's movement. The camera movement is worked out once at the top from `A900` +
   `A910` and `A904` + `A914`, and the loop is written twice so that a still camera skips the
   third test.
2. `00B188`, collisions, also from last frame's draw list:
   - `00B1A6` sets eight list pointers and calls `00B260` for player 1, player 2 and `A800`,
     then `00B250` runs it over the draw list. For each object with a non-zero `$21` it clears
     `$22`, adds the record to the list for each role bit it has, and writes box A
     (`30`-`36`) if it has any A role and box B (`38`-`3E`) if it has any B role, mirroring
     the offsets when the sprite is flipped. The counts go to `F734`-`F742`.
   - Pass 3 (A1 x B0), pass 1 (A7 x B4), pass 2 (A5 x B6), pass 4 (A3 x B2), in that order.
     Pass 3 first matters: an object grabbed in pass 3 gets `$22` bit 1, and passes 1 and 2
     skip any A object with that bit.
   - A pair overlaps when A's right is not left of B's left, A's top is not below B's bottom,
     A's left is not right of B's right, and A's bottom is not above B's top (edges touching
     count). Pass 1 tests them in the order right, top, left, bottom; passes 2, 3 and 4 in the
     order left, bottom, right, top.
   - Passes 1 to 3: an A object already marked in this pass or grabbed in pass 3 is skipped,
     and so is one with `$23` bit 2 set (pass 1 checks that bit only once a pair overlaps); so
     is a B object already marked, and an object paired with itself. On a hit,
     both get their `$22` bit, B's `$40` gets A and A's `$42` gets B, owner and kill-type bits
     are copied across `$23`, and A's vitality `$24` loses B's damage `$26` unless it's already
     negative. In pass 1, if A is a player whose kind is `540` it takes no damage, and if the
     player's byte `$CC` is negative the damage is halved. After a hit the A object stops
     looking, so each A takes at most one hit a frame in passes 1 to 3; a B object can't hit
     twice because its own bit is checked. Pass 1 has a branch for B objects with `$23` bit 3
     (items): touching a non-player marks them without damage and carries on.
   - Pass 4 tests every pair with no early stop. On overlap it calls `00B78C`, which for an
     ordinary A object (`$44` = 0) uses the platform's `$46` to decide which side was touched,
     moves the A object out by the overlap, sets bits in both objects' `$47`, and adds the
     platform's velocity to the A object's position, so it rides along. Players (`$44` = 4)
     take their box from `012558` and resolve through `00B93A`.
3. `01F65E` resets the draw list pointer `F758` to `ED00`. The players run (`00F0E2`), then
   their shots (`018BE6`), which add themselves to the draw list.
4. `00391C` (stage script), `038882`, `0295D0` (difficulty).
5. `01ABC8`, the walk:
   - Returns at once if `F705` bit 7 is set (probably paused). Counts `808C` down while it's
     not negative. Copies the players present (`A200`) to `80E6`, clearing the bit of a
     player whose vitality is zero or less.
   - Calls the spawner `01ACF0`.
   - If `A800` is in use: calls its handler, clears `$22` and `$47`, deletes it if byte 2 bit
     4 is set or if bit 1 is set and it's outside the box. `A800` is not added to the draw
     list; `001C32` and `00B188` handle it by name.
   - For each of the 64 records from `C800` up: if the kind is 0, step on. Otherwise call the
     handler through the table at `00054C`, clear `$22` and `$47`, and if byte 2 bit 4 is set,
     clear the record with `01ADB0` and step on. Otherwise add the record to the draw list,
     and if bit 1 is set and the record is outside the box, clear it. The box keeps x from
     `$70` to `$1D0` and y from `$40` to `$170`: 16 pixels beyond the screen at the left, right
     and bottom, 64 at the top.
6. `01F66E` stores the draw list's length in `F75A`.
7. `001C32` draws the players, `A800` and the draw list (sprites notes).

So a record behind the walker that's created during the walk doesn't run, isn't drawn and
isn't moved or collided until next frame; one created ahead of the walker runs in the same
frame it was made. An object first takes part in collisions the frame after its handler has
first run, and the boxes it's tested with are the ones from the end of the frame before.

### Damage, death and explosions

Damage is only subtracted; nothing else is called. Each handler checks its own `$24` (and
`$22`, `$42`, `$23`) when it next runs. A soldier-type enemy that finds itself dead calls
`0035D6` to add score for the credited player and calls `02A906`. Then, if its `$23` bit 4 is
clear, `02AAE2` changes its own kind to a dying kind (`054`, `070`, `074` or `07C`), picked from
the random seed `FF08` without stepping it; if the bit is set the handler makes it kind `110`
instead (probably knocked flying). A dying
soldier creates kind `100` explosions in the explosion band at random offsets, one every 4
frames: `054` makes 4, `070` makes 12. Each explosion runs its 27-frame animation and deletes
itself, so one dead soldier means at most five records alive at once for `054`, or eight
for `070`. A destroyed
structure makes many more: when the tree house (`0B4`) went, the band held 9 `100`
explosions and 8 `104` fireballs together (`scratch/objects/where_0_47.png`). The burst kind
`08C` makes a fan of `104` fireballs in one frame, 7 in the dice stage profile. Explosion
records have `$21` = 0, so they cost nothing in the collision passes, only in the list build,
the walk, motion and drawing. In `00B260` a record with `$21` = 0 costs about 40 cycles.

### When the pool is full

There's no single allocator, so the pool is never "full" as a whole; a band is. Every caller of
the nine allocator entry points checks the result (106 call sites, each checked with a
search of the disassembly; a few save a register with `movem` first, which keeps the flag).
When a band is full:

- an enemy shot isn't fired (`055F6A`), an explosion isn't made (`055FC0`);
- `055F84` reuses the first explosion it finds instead;
- a spawn-list enemy is lost for good: `01ACF0` moves past the entry whether or not it was
  created.

In the runs made for these notes (`scratch/objects/census.py`, 50 to 60 seconds of each of
the first four stages with two players), the most records in use at once was 30 of 64 (mine),
27 (jungle), 22 (dice) and 18 (airship). The explosion band reached 22 of its 28 records in the
jungle. No band filled, and every spawn-list entry found a free record.

## 5. Where the time goes

### By part, cycles per finished frame

| Profile | Live records | Walk (own code) | Handlers | Spawner | Motion `01F6F6` | Collisions `00B188` | of which list build |
|---|---|---|---|---|---|---|---|
| `ship_2p_flame` | 15.5 + `A800` | 6,162 | 7,258 | 162 | 3,503 | 20,521 | 9,597 |
| `ship_2p_lightning` | 15.1 + `A800` | 6,078 | 7,155 | 162 | 2,933 | 15,934 | 7,099 |
| `mine_2p_flame` | 15.5 | 5,736 | 7,066 | 162 | 4,401 | 12,402 | 7,547 |
| `jungle_1p_force` | 9.1 + `A800` | 5,242 | 6,501 | 165 | 2,960 | 8,232 | 4,469 |
| `jungle_2p_flame` | 7.7 + `A800` (0.7) | 4,823 | 2,423 | 163 | 2,994 | 8,896 | 5,945 |
| `mine_2p_chaser` | 8.2 | 4,489 | 2,691 | 162 | 4,720 | 6,877 | 5,030 |
| `dice_2p_chaser` | 6.3 + `A800` | 4,435 | 4,292 | 162 | 3,651 | 6,194 | 4,449 |

The profiles' averages hide peaks. Run frame by frame (`census.py`), the pool held at most 30
records, and the collision lists at most 47 entries (`pairs.py`).

### The walk's fixed cost

The loop at `01AC62` costs 46 cycles for each empty record: `move.w (a5),d0` (8), `beq.w`
taken (10), `lea $60(a5),a5` (8), `cmpa.w #$E000,a5` (10), `bcs.b` taken (10). The test and
step together came to 2,997 cycles a frame in every profile (1,180 to 1,191 for the test,
1,806 for the step), because all 64 records are visited whatever is in them. The part before
the loop, with `A800`, is about 300. So about 3,300 cycles a frame go to walking the pool
before any handler runs.

On top of that each live record costs about 185 cycles in the walk (`ship_2p_flame`: 2,861 for
15.5 records): the table lookup and call (36), clearing `$22` and `$47` (32), the deletion test
(28), adding to the draw list (32), and the off-screen test (about 78 when bit 1 is set).

### Per object, everything included

Adding up an object's share of each part (`ship_2p_flame` figures):

- the walk, about 185;
- motion, about 120 (3,503 over 29 draw-list entries);
- the list build, about 40 with no roles, about 410 to 440 with roles (9,597 less 32 x 40, over
  20.2 objects with roles);
- its pair tests, 60 to 90 each (below);
- its handler (the table above);
- drawing, in `001C32` (sprites notes).

So an explosion costs about 460 cycles a frame before drawing, an enemy shot about 800 (it's
collision-active half the time), a soldier on the jungle stage about 3,100, and an armored
soldier on the airship about 1,900.

### Handlers

`scratch/objects/handlers.py PROFILE` lists them. In `ship_2p_flame` two kinds are 86% of the
handler time: `37C` (4 armored soldiers, 4,261 cycles; a quarter of each is the angle
calculation for aiming) and `290` (8 girders, 1,997). In the jungle the soldiers `048` dominate
when present (2,741 in `jungle_1p_force` for 1.1 soldiers). Of a soldier's 2,410 cycles, about
1,000 are background tests: 3.6 calls of `00B94A` a frame at 277 each, through `029B7E`
(ground), `029A40`/`029AA0` (walls) and the ceiling tests.

The background test is worth noting for itself. `00B94A` and `00B95A` together ran 10 to 14
times a frame in every profile but the mine's, costing 2,960 (`ship_2p_flame`, mostly the
players), 2,920 (`jungle_2p_flame`), 3,550 (`jungle_1p_force`) and 3,900 (`dice_2p_chaser`)
cycles a frame. 106 cycles of each `00B94A` call are its wrapper.

Multiplication and division don't matter here: the only hot `divu` in the object code is the
angle routine's, 340 to 430 cycles a frame on the airship and almost nothing elsewhere.

### Collisions

Pair tests per frame, from the profiles (outer objects x inner objects):

| Profile | Pass 1 | Pass 2 | Pass 3 | Pass 4 | Hits a frame |
|---|---|---|---|---|---|
| `ship_2p_flame` | 1.7 | 31.1 | 0 | 44.3 | 4.7 (pass 4) |
| `ship_2p_lightning` | 1.2 | 9.9 | 0 | 42.3 | 4.7 (pass 4) |
| `jungle_2p_flame` | 0.3 | 26.4 | 0 | 0 | 0.1 |
| `mine_2p_flame` | 2.6 | 39.4 | 0 | 0 | 0.3 |
| `dice_2p_chaser` | 0.8 | 6.4 | 0 | 0.5 | 0.1 |

Frame by frame (`pairs.py`, counting every pair before early exits), the most in one frame was
84 on the airship, 72 in the jungle, 64 in the mine and 42 on the dice stage. This is not a
quadratic problem: the lists are short. A pair test costs 40 cycles when the first comparison
rejects it and 100 when all four pass. Measured averages: pass 2 at 86 cycles a pair
(`ship_2p_flame`), 57 (`jungle_2p_flame`), 70 (`mine_2p_flame`); pass 4 at 80 a pair plus about
415 for each contact resolved.

The list build is the bigger cost. An object with one B role and no flip, such as an enemy
shot, takes 402 cycles through `00B260`: 98 to load it and pass over the A side, 110 to sort
its role bits (four bit tests whatever is set), 52 to test the two flip bits, 128 to write the
four box edges (32 each), and 14 for the loop. An object with both roles pays twice for the
sorting, the flip tests and the box.

## 6. What could be made faster

Every change here has to leave the game's memory the same after each frame of game. The test
is `tools/harness/same.py`, which plays the original and the changed ROM with the same buttons
per finished frame and compares RAM page by page, including the pool, the collision lists and
the random seed `FF08`. None of these changes the order objects are handled in or the number
of calls to `003630`. The ROM is nearly full (`tools/build_rom.py` lists the free runs: 1,268,
613, 314, 212 and 177 bytes), so ROM space is a real constraint for the larger ones.

### 6.1 Rewrite the collision list build (`00B260`)

**What would change.** Two things, giving the same lists in the same order and the same
`30`-`3E` values.

- Test the flips once per box: `move.b $E(a5),d0` (12), `andi.b #$18,d0` (8), `bne.s` to a
  flipped path (8 when not taken) is 28 cycles, against two `btst` on memory (16 each) and two
  branches (10 each), 52. `D0` is free at that point for the A box and `D1`'s low byte for the B
  box, since the role bits have already been used.
- Sort the role bits with a jump instead of four tests: mask the four bits, look up a stub in
  a table indexed by the masked value (86 bytes for values 0 to `$55`), and jump to a stub that
  writes to just the lists needed. About 40 cycles plus 8 a list, against 20 for the mask
  test and about 90 for the four tests now.

**Saving.** About 24 per box and about 50 per role present, so about 74 for each role an
object has. `ship_2p_flame` has 5.9 A roles and 16.2 B roles a frame: 22.1 x 74 = about 1,640
cycles a frame. `jungle_2p_flame`: (5.4 + 7.9) x 74 = about 980. Heavy frames with 22 roles:
about 1,630.

**What could go wrong.** The loop keeps its counter in the high word of `D1` with `swap`, and
uses all eight list pointers in `D4`-`D7` and `A0`-`A3`, two of them swapped in and out with
`exg`; the stubs have to keep both. The tables and stubs need about 500 to 600 bytes of ROM.

**Proof.** `same.py` on all four stages with each weapon; the lists at `B800`-`BE00` and the
boxes are in the compared RAM.

### 6.2 Unroll the walk's loop (`01AC62`)

**What would change.** Write the loop four (or eight) times over, with the live-record code
inline in each copy so the skip is a short branch, and test the end only once per four (or
eight) records.

**Saving.** Per record: test 8, `beq.s` taken 10, `lea` 8, and a quarter of the end test (10 +
10) is 31 cycles, against 46. That's 15 x 64 = 960 cycles in every frame, whatever the load,
plus 4 more for each live record (a short `beq` not taken is 8 rather than 12). Unrolled eight
times it's about 1,120.

Fully unrolling with absolute addresses (`tst.w $C800.w` and so on, 22 cycles for an empty
record) and a shared subroutine for live records saves more when the pool is nearly empty but
less when it's busy, since each live record then pays 22 more for the call: about 825 in
`ship_2p_flame`, 1,180 in `jungle_2p_flame`, only about 160 with 30 records live. The four-way
inline version is the better one for the frames that are late.

**What could go wrong.** Each copy of the live code is about 82 bytes, so four copies need
about 360 bytes and eight about 700; both fit in the largest free run. The handlers must still
see `A5` pointing at their record, and must leave it there (they do now, since the walk uses it
after the call).

**Proof.** `same.py`. Nothing about the order changes.

### 6.3 Take the call out of the background test wrapper (`00B94A`)

**What would change.** A new `00B94A` with `00B95A`'s body (72 bytes) between its two `movem`
instructions, instead of a call to it. It can't grow where it is, because `00B95A` starts 16
bytes later, so it would go in free ROM, and the 43 places that call `00B94A` or the five small
wrappers after it (`00BA4C`, `00BA74`, `00BAA4`, `00BAFC`, `00BB34`) would be pointed at the new
copies. They are all `jsr` with a long address, so each can be changed where it stands. The body
reads a table at `00B9A2` relative to the program counter, which only reaches 127 bytes, so the
table (at most 128 bytes) would be copied beside the new code. `00B95A` stays for its own
callers.

**Saving.** The `jsr` (18), `nop` (4) and `rts` (16): 38 cycles a call (26 if the table is
reached through `A0` with an absolute `lea` instead of being copied). There were 10.0 calls a
frame in `ship_2p_flame`, 10.3 in `jungle_2p_flame`, 12.2 in `jungle_1p_force` and 14 in
`dice_2p_chaser`: 380 to 530 cycles a frame. In the airship and jungle profiles over 90% of
these calls come through the wrappers `00BA4C`, `00BAA4` and `00BAFC`, from the players' code
and the items, so this helps the players' notes more than the enemies.

A tighter version could save about 60 a call by saving only `A0` and one data register and
working out the map index without the `movem` pair. It would have to keep the condition codes
`00B95A` returns (callers branch on Z straight after), so the restores would have to come before
the last `move.b` into `D2` or use instructions that don't touch the flags.

**What could go wrong.** Missing a caller (the search found 21 calls of `00B94A` and 27 of the
wrappers, five of them the wrappers' own `bsr`); the copy has about 250 to 350 bytes to find.

**Proof.** `same.py`. The copied instructions are the same ones.

### 6.4 Smaller ones

- **The order of the box comparisons in passes 2 and 4.** In `ship_2p_flame`'s pass 2 the first
  comparison never rejected a pair (21,052 reached it, 21,052 went on), so every pair paid for
  it; in `jungle_2p_flame` it rejected 40%. Since nothing happens until all four comparisons
  pass, any order gives the same result. The best order depends on the stage, so it would have
  to be measured; the gain is at most 10 to 20 cycles a pair, a few hundred a frame.
- **Motion (`01F6F6`).** Each draw-list entry costs 74 cycles with nothing to do and the camera
  still, 90 with the camera moving, plus 40 for each axis it moves on. A jump on the low bits
  of byte 2 would save about 10 an entry, 300 a frame. Not worth much.
- **The live-record code in the walk.** The two `btst` on byte 2 can't be done faster from a
  register (a load and two register tests cost the same 32), and the draw list pointer can't
  stay in a register because handlers use them all. About 10% at most.
- **The angle routine (`003202`).** The `divu` averages 124 cycles. Swapping it for a table
  would have to give exactly the same angle for every input to keep the game the same, which
  could be checked exhaustively offline for the distances that occur, but it would save only
  about 350 cycles a frame on the airship.

### Looked at and not recommended

- **Dropping the walk's `clr.b $22(a5)`.** `00B260` clears `$22` again before the passes, but
  only for objects with roles, and other objects' handlers can read a record's `$22` between
  the two. 250 cycles a frame isn't worth the risk.
- **Not writing the boxes of objects whose partner list is empty.** It would skip work in the
  jungle and mine (no platforms), but `30`-`3E` would then hold stale values, which changes RAM
  and so can't pass `same.py` without exempting those bytes, and handlers might read them.
- **A free list or a count of live records.** Every allocator and many handlers write the kind
  word directly (some write into the next record by address), so keeping any extra structure
  right would mean finding all of them.
- **Doing fewer background tests or angle calculations per object.** That changes what the
  game does.

### Adding it up

For `ship_2p_flame`: 6.1 about 1,640, 6.2 about 960, 6.3 about 380, 6.4 a few hundred: roughly
3,000 to 3,500 cycles a frame, 2.5% of a frame. For the jungle about 2,300. This part of the game
can't remove the slowdown alone, but it's a fair share of the 5% to 15% that the heavy scenes
are over.

## 7. Possible bugs and oddities

### The spawner's fallback looks in the wrong place

- **Where:** `01AD32`, `01AD86`, `01AD9A`.
- **What happens:** when an entry's slot range has no free record, the spawner is meant to
  replace a kind-`D8` record. But `01AD86` leaves `A5` just past the end of the range when it
  fails, and `01AD9A` starts from `A5`, so it tests only the one record at the end address
  (outside the range) and gives up. If that record happened to be kind `D8`, it would be
  cleared and the new object put there, outside the intended range. For a range of `A800`
  alone, the record it looks at is `A860`, which isn't a record at all: if the word at `A860`
  were `$00D8`, the spawner would clear 96 bytes at `A860`-`A8BF` and write an object there.
- **How sure:** the reading is certain. Whether it ever happens isn't: nothing in the reached
  code creates kind `D8`, `A860` was 0 throughout a 240-second run of the jungle, and no spawn
  found its range full in any run. In practice a full range just means the spawn is lost.
- **How to see it:** fill a spawn range (poke kinds into it) just before an entry's x is
  reached, and watch the entry pass without creating anything.

### Records freed off screen stay in the draw list

- **Where:** `01AC86`-`01ACBA`.
- **What happens:** the walk adds a record to the draw list before its off-screen test, so a
  record deleted for being off screen is in the list as an all-zero record. Drawing, motion and
  the collision list build all skip it (byte 2 and byte `$21` are 0). But if a handler later in
  the same walk creates a new object in that record (for instance an enemy shot in the shot
  band), the new object is drawn that frame and moved and collided the next, before its handler
  has ever run, unlike other new objects. Whether this shows depends on what the creator writes:
  most creators leave byte 2 and `$21` for the handler to set, and then nothing happens.
- **How sure:** the order is certain; a visible effect hasn't been seen.
- **How to see it:** watch a frame in which a bullet leaves the screen and another is fired by
  a later record, and compare the draw list with the pool.

### A new object's first frame depends on where it lands

- **Where:** `01ABC8`.
- **What happens:** an object created in a record the walk hasn't reached yet runs its handler
  the same frame; one created behind the walk waits a frame. Explosions and shots appear one
  frame later or earlier depending on which free record they got. It's deterministic, so it
  doesn't matter for the patch, but it's a one-frame difference in behavior.
- **How sure:** certain.

### Collisions use last frame's draw list and positions

- **Where:** `00B188`, `01F6F6`.
- **What happens:** the boxes are computed at the start of the frame, after motion, from the
  objects drawn last frame. A handler that moves its object directly (as the girders do) is
  tested at last frame's position, while velocity-driven movement from `01F6F6` is already
  applied. An object created this frame can't collide until the frame after it first runs.
- **How sure:** certain. It's how the game plays, not something to change.

### Pointers to other records aren't checked

- **Where:** `$40`, `$42` and handler links such as `$5C` (`03183A` copies a girder's y from
  `$5C`).
- **What happens:** a record can point at one that has since been freed or reused, and most
  readers don't check. `05684E` does check (it compares the parent's back-pointer with itself),
  which suggests the authors knew. `02A944` reads the record in `$42` even if it's 0, which reads
  the ROM at `000006`: harmless.
- **How sure:** that the checks are missing is certain; a case where it matters hasn't been
  found.

### Writing into the next record without looking

- **Where:** `0223BA`, in kind `624`'s setup.
- **What happens:** it writes kind `628` into the record after its own without testing that the
  record is free. Kind `624` belongs to the code around `020000`-`023000`, near the screens
  after play, where the layout of records is probably fixed by design.
- **How sure:** the write is certain; which screen it's on and whether anything can be in the
  next record there isn't known.

### Off-screen box is lopsided

- **Where:** `01AC9A`-`01ACB6`.
- **What happens:** objects that ask to be deleted off screen survive 64 pixels above the top
  but only 16 beyond the other edges. Probably deliberate, for things that fall in from above.

## 8. Open questions

- What `F705` bit 7 is (probably pause) and what the countdown `808C` is for.
- The rest of byte `$03` and byte `$23`, and the meaning of each bit of `$46` and `$47` in pass 4.
  What `00B93A` does for the players in pass 4.
- What `038882` is. It reads the pads and dispatches on `80C2`, idle in every profile; probably
  demo playback.
- Kinds not yet identified: `0D4`, `1D4` (seen only off screen), `1F8`, `2A0`, and most of the
  370 handlers, which belong to stages and bosses the bot hasn't reached.
- Whether the jungle list's second `1A8` entry (the soldier generator with parameter `$10`)
  arrives while the first still holds `A800`. If so it is dropped, since `A800` is its only slot.
  The bot didn't get that far in 240 seconds.
- The peaks: the profiles are averages, and `pairs.py` and `census.py` sample frames but don't
  time them. A profile of just the late frames would show which of these costs are high when it
  matters.
- `00A37A`'s tile streaming (`009C02`, `009CA6`, `009E30`, `00A130`, `00A1F8`, `00A2AA`) wasn't read;
  it belongs in the background notes.
