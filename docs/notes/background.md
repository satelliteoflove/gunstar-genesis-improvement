# The background, scrolling, and the collision pass at 00B188

## 1. Summary

The brief for this file assumed `00B188` was the background. It isn't. `00B188` is the
collision pass between objects: once a frame it works out a hit box for every object that
has one, sorts the objects into eight lists by what they can hit or be hit by, and tests
four pairs of lists against each other (players against enemy attacks, enemies against
player shots, things against solid platforms, and one more pairing for touching). It costs
twice as much on the airship because more objects there carry hit boxes and because the
airship's deck is made of seven or eight solid platform objects that everything standing on them is
tested against.

The background is drawn by `00A37A`, which runs near the end of the play frame (after the
sprite table is built). The map is held in RAM as a three-level structure (a layout of
256-pixel chunks, chunks of 32-pixel blocks, blocks of 4x4 tiles), and a 64x64-tile copy
of plane A is kept in RAM at `FF0000` both as the source for video memory and as the map
that terrain collision reads. While the camera has any velocity at all, `00A37A` rebuilds
the leading row or column of that RAM copy from the map and queues a DMA of the leading
row or column to video memory, every frame, whether or not the camera has crossed into a
new tile. On the airship the camera moves less than a pixel a frame and crossed an 8-pixel
boundary in only 3% of the frames that drew, so about 97% of that work is repeated with
identical results. `00A630` moves the scroll positions by their velocities, `01F6F6` moves
objects by their velocities and shifts them by the camera's movement, and the per-screen
vertical blank hook `001416` does nothing in play but leave H-blank interrupts switched
off: none of the stages profiled use H-blank effects. The stages' per-line and per-column
scroll effects come from stage code writing the scroll tables in RAM.

## 2. Routines

Cycles are per finished game frame, self time, from the profiles named (see section 5).

### Collision between objects (`00B188` and below)

| Address | What it does | How often | Cost |
|---|---|---|---|
| `00B188` | Returns at once if the game is paused (`F705` bit 7). Otherwise calls `00B1A6`, `00B60E`, `00B3F8`, `00B532`, then falls into `00B6FA`. | once | 104 |
| `00B1A6` | Points four address registers and four data registers at the eight lists (`B800`, `B8C0`, `B980`, `BA40`, `BB00`, `BBC0`, `BC80`, `BD40`, `$C0` bytes each), runs `00B260` on the players `A400`, `A600` and the record at `A800`, then `00B250` on the draw list, then stores the eight list lengths at `F734`-`F742`. | once | 456 (the setup and counts) |
| `00B250` / `00B25E` | Walks last frame's draw list (`ED00`, length `F75A`) calling the body of `00B260` for each record. | once | 136-274 |
| `00B260` | One object: if byte `21` is 0 it has no collision and is skipped. Otherwise clears byte `22` (this frame's hit results), adds the object to up to four of the eight lists according to bits of byte `21`, and computes one or two boxes from its position (`10`, `14`) and signed byte offsets, mirrored when the flip bits 3 and 4 of byte `0E` are set. Box 1 comes from bytes `28`-`2B` into words `30` (top), `32` (bottom), `34` (left), `36` (right). Box 2 comes from `2C`-`2F` into `38`, `3A`, `3C`, `3E`. | 15-33 times | about 290 a call on the airship; 4,300-9,300 in all |
| `00B60E` | List `BC80` (byte `21` bit 1, box 1) against `BD40` (bit 0, box 2). On overlap sets bit 1 of `22` on the first and bit 0 on the second, records each in the other's word `40`/`42`, and if the second is a player marks bits 7 or 6 of the first one's byte `23` with which player. Probably things players pick up or touch. `BD40` was empty in every sample taken on the airship. | once | 38-71 |
| `00B3F8` | List `B800` (bit 7, box 1) against `BA40` (bit 4, box 2). On overlap the first loses vitality (word `24`) by the second's damage (word `26`), halved for a player with bit 7 of byte `CC` set and skipped for kind `$540`. Sampled on the airship, `B800` held the two players and `BA40` an enemy attack (kind `$090`). There's also a branch where the second has bit 3 of byte `23` set and isn't a player, which looks like grabbing. | once | 119-551 |
| `00B532` | List `B980` (bit 5, box 1) against `B8C0` (bit 6, box 2). The same damage rule without the player cases. Sampled: `B980` held enemies (kind `$37C`), `B8C0` the players and their flame shots (kind `$178`). | once | 691-3,640 |
| `00B6FA` | List `BB00` (bit 3, box 1) against `BBC0` (bit 2, box 2): solid objects. For each object in `BB00`, `00B764` fetches its box (a two-way jump on word `44`: its own box, or a routine at `012558`). For each overlapping solid, `00B78C` pushes it out (again by word `44`: the routine at `00B7A0`, or `012574`) and sets bit 2 of the solid's `22` and bit 3 of the other's. Sampled on the airship: `BBC0` held 7 or 8 platform pieces (kind `$290`), `BB00` the players and enemies. | once | 52-3,884, plus `00B764` up to 489 and `00B78C` up to 1,978 |
| `00B7A0` | The push-out. Byte `46` of the solid says which of its sides are solid (bits 0-3) and bit 7 changes the rule. The pushed object is moved to the edge, its box words are moved with it, bits of byte `47` on both are set to say which side touched, and the solid's velocity (`18`, `1C`) is added to the pushed object's position, so things ride on moving platforms. | per contact, 4.7 a frame on the airship | about 410 a contact |

### Terrain lookups (called by objects, not by `00B188`)

| Address | What it does | How often | Cost |
|---|---|---|---|
| `00B95A` | Terrain under a point. Takes a sprite-space x and y in `d0`, `d1`, adds `A954`/`A956` to make world coordinates, reads the tile entry at that spot in the RAM copy of plane A (`FF0000`), and looks up the tile number in a 2048-byte table at `FF7800` to get a terrain type in `d2`. If the type is nonzero, the tile's flip bits pick a mirrored type through a small table at `00B9A2` (probably slopes). | 2-14 a frame | about 174 a call |
| `00B94A` | The same, but saves and restores `d0`, `d1` and `a0` around it. | 2-14 a frame | about 106 a call on top of `00B95A` |
| `00BA4C`, `00BA74`, `00BAA4`, `00BAFC`, `00BB34` | `00B94A` with a filter on the type, for different callers. | a few a frame | 40-60 a call |
| `00BB74` | A cut-down `00B95A` without the flip handling, called once a frame by each player shot. | 1.4-12 a frame | about 158 a call |

### Scrolling and drawing

| Address | What it does | How often | Cost |
|---|---|---|---|
| `00A630` | Returns if paused. Adds each velocity to its position: `A930`-`A93C` to `A920`-`A92C` and `A910`-`A91C` to `A900`-`A90C`, all 16.16 fixed point. Sets `A954` = `A900` - `$80` and `A956` = `A904` - `$80`. | once | 424, always |
| `01F6F6` | Moves objects. Works out how many whole pixels the camera (`A900`, `A904`) is about to move. For the two players (`01F862`: velocity clamped to `A978`/`A97C`; `01F8C0`: extra velocity at `88`/`8C`), the record at `A800` and every record in last frame's draw list, adds velocity `18` to x if bit 3 of byte `02` is set and `1C` to y if bit 2 is, and subtracts the camera's movement if bit 0 is (positions are kept in screen coordinates, so things fixed in the world have to be moved against the camera). | once | 2,900-4,700 |
| `00A37A` | The background's frame. Calls `00A434` and `00A53E` (scroll tables), `00A3F6` (plane B), then plane A: columns through `00A3B8`, rows through `00976C`/`009814`, or on the airship `009790`/`009830` instead. Details in section 4. | once | 1,400-6,200 |
| `00A434` | The horizontal scroll table in RAM (`F710` points to it: `FFE400`). Full-screen mode: writes `-A900` and `-A908`. Per-cell mode: writes one plane's 28 entries (every 32 bytes). Per-line mode: one plane's 224 entries (every 4 bytes, unrolled 8 at a time). The plane whose bit 7 is set in `A95A` (plane A) or `A95B` (plane B) is left for stage code to fill. | once | 106 full; about 500 per-cell; about 3,000 per-line (not seen) |
| `00A53E` | The vertical scroll table (`F714` points to it: `FFEC00`). Full mode: `A904` - `A012` and `A90C` - `A016` (`A012`/`A016` are screen-shake offsets set by the timers at `01F914`). Two-column mode: 40 stores for one plane, unrolled, of which only the first 20 are inside the table that gets sent (see 6.3). Bit 6 of `A95A`/`A95B` leaves a plane to stage code. | once | 122 full; 604 two-column (airship) |
| `00976C`, `009790`, `0097B4`, `0097D8`, `0097F4` | Work out where to build: the drawing position (`A920`/`A924` for plane A, `A928`/`A92C` for B) plus an offset chosen by the sign of the velocity, then jump to the builder. | when drawing | about 60 each |
| `009814`, `009830`, `00984C`, `009870`, `00988C` | The same for the DMA that follows. | when drawing | about 60 each |
| `009C02` | Plane A row: 16 blocks across, two tile rows, all 64 columns of the RAM copy (128 entries). | per frame while moving vertically | about 3,570 a call |
| `009CA6` | The airship's plane A row: 11 blocks, two tile rows, 44 columns (88 entries). | every frame on the airship | about 2,510 a call |
| `009E30` | Plane A column: 16 blocks down, two tile columns, all 64 rows (128 entries). | per frame while moving sideways | about 4,660 a call |
| `009D4A`, `009D88`, `009DBC` | Queue a plane A row DMA: one row of 64 entries, two rows (bit 5 of `A95A`), or the airship's 32 entries starting at column 8. | as above | about 520 a call on the airship |
| `009EFC`, `009F3C` | Queue a plane A column DMA: gathers 32 entries (one column) or 64 (two columns, bit 4 of `A95A`) from the RAM copy into a buffer at `F70E` (`009F8E`, `00A040`) and queues a DMA with the VDP's increment set to `$80`. | as above | about 1,000-1,700 |
| `00A130` / `00A1C8` | Plane B row: one tile row, 64 entries, and its DMA. | per frame while plane B moves vertically | about 2,730 + 160 a call |
| `00A1F8` / `00A2AA` | Plane B column: one tile column, 32 entries, and its DMA. | per frame while plane B moves sideways | not seen in the profiles |
| `0098AC` + `009974`, `009AD0` + `009B94` | Full redraws of plane A and plane B into RAM, then a DMA of the whole plane with the Z80 stopped. Reached through `00A692`/`00A6A2` from stage code and `00970C`/`00973C`. | at stage start and when stage code asks | not in the profiled stretches |
| `001AB8` | Block poke: copies a 4x4 tile block from a source address into the RAM copy of plane A and queues four 4-entry DMAs for it. Used by stage code and some objects for animated or changing parts of the map. | 0-0.2 a frame | about 1,100 a call |
| `0012F4`, `00134A` | Queue the scroll table DMAs every frame (step 10 of the frame in `how-the-game-works.md`): the horizontal table is 2 words in full mode and 512 words otherwise; the vertical table is 2 words, or 40 in two-column mode. | once | 548-560 together |
| `001416` | Per-screen video hook, called at the start of every vertical blank, late or not. Jumps through the eight-entry table at `001420` by `F74A`. | every video frame | 76 in play |

### The vertical blank hooks and the H-blank handler

The H-blank interrupt's vector (at `$70`) points to `FFEE00`. Each hook installs its handler
there through the list interpreter `0022DE` (command 0 copies a block whose first word is its
length to an address in RAM), one time, using `F74E` as a step counter, and then on every
later vertical blank does its per-frame part.

| `F74A` | Hook | What it does |
|---|---|---|
| 0 | `001440` | Turns H-blank interrupts off (clears bit 4 of register 0's copy at `F7D0`) and writes an `rte` at `FFEE00`. Afterwards just returns. **This is the only hook seen in play on all four stages.** |
| 4 | `001462` | Installs `001698` (the handler sets the plane A vertical scroll from the word at `(a6)+`), interrupts every line, and sets `a6` to `9600` each frame. Used by the title screen (`01B512`, `01B5EA`). |
| 8 | `001534` | Installs `001704`, a handler with several states counted in `F750`; also writes scroll values directly at the start of the frame. Not seen. |
| `$C` | `0014A6` | Installs `0016B0` (plane B vertical scroll per line from `(a6)+`). Not seen. |
| `$10` | `0014EA` | The same handler every fourth line, and copies 28 longs from `9400` to `9600` each frame (a double-buffered table). Not seen. |
| `$14` | `0015C8` | Installs `001782`, a split-screen handler that partway down the screen changes plane addresses and scroll registers. The opening story (`01CE2C`, `01CF08`) and `0231E2`. |
| `$18` | `00161A` | Installs `0016C8` (writes one palette entry per four lines from `(a6)+`, table at `9800`). `023666`. |
| `$1C` | `00165E` | Installs `001698` with an interrupt every eighth line. Not seen. |

`0484E6` and `043D3C`, in object code, set `F74A` and `F74E` back to 0, so some bosses
probably use an H-blank effect, but none ran in the profiled stretches.

The code that runs from RAM at `FF2000` (in the profiles' start-of-run counts) is copied
from `062F7A` on screen `$48`, before the story, and is overwritten by plane B's RAM copy
once play starts. No code ran from RAM in any profiled stretch of play.

## 3. Data

### The camera and scroll positions

All are 16.16 fixed point longs; the high word is the pixel.

| RAM | Meaning |
|---|---|
| `A900`, `A904` | Plane A's scroll: the world x of the screen's left edge and the world y of its top line. This is the camera. |
| `A908`, `A90C` | Plane B's scroll. |
| `A910`-`A91C` | Their velocities, added each frame by `00A630`. |
| `A920`-`A92C` | The drawing positions, which say where rows and columns are built. They normally equal `A900`-`A90C`; on the jungle stage plane B's scrolls while its drawing position stays put, because its picture fits in the plane and repeats. |
| `A930`-`A93C` | The drawing velocities. Stage code (the camera code is in the stage scripts around `003E00`-`004B60`) usually sets them together with `A910`-`A91C`. **A row or column is drawn in every frame in which the matching one is nonzero.** |
| `A954`, `A956` | `A900` - `$80` and `A904` - `$80`: add them to an object's x and y (which are sprite coordinates, 128 at the screen's edge) to get world coordinates. |
| `A95A`, `A95B` | Flags for plane A and plane B. Bit 7: stage code fills this plane's horizontal scroll. Bit 6: stage code fills its vertical scroll. Bit 5 (A only): rows are sent two at a time. Bit 4 (A only): columns are sent two at a time. Bit 3: don't draw columns. Bit 2: don't draw rows. |
| `A98E` with `A204` = 8 | The airship's row mode (`A204` is probably the stage, `A98E` a stage-script setting). |
| `A010`-`A017` | Screen shake: `A010`/`A014` count down, `A012`/`A016` are the offsets subtracted from the vertical scroll and added to sprite y. |
| `F710`, `F714` | Pointers to the horizontal (`FFE400`) and vertical (`FFEC00`) scroll tables in RAM. |
| `F70E` | Where gathered columns go before their DMA: a buffer growing up from `F400`, beside the DMA queue that grows down from `F400`. |
| `F7D0`-`F7F4` | Copies of the VDP registers. In play: plane A at `C000`, plane B at `E000`, window at `D000` covering the top 3 tile rows (the status bar), sprites at `F400`, horizontal scroll table at `F000`, H40 mode, planes 64x32 tiles (512x256 pixels), H-blank interrupts off. Register 11 (`F7E7`) was `00` (full-screen scroll) on the jungle, `02` (per-cell horizontal) on the dice stage, `04` (two-column vertical) on the airship, and all three at times on the mine. |

### The map in RAM

Each plane's map has three levels. For plane A:

- **Layout**, `FF7000`, 32x32 bytes: each byte is a chunk number, and each chunk covers
  256x256 pixels, so a map can be up to 8192 pixels each way. The byte for world (x, y) is at
  `(y / 256) * 32 + x / 256`.
- **Chunks**, `FF6000`, 64 bytes each (so up to 64 chunks): 8x8 block numbers, each block
  32x32 pixels.
- **Blocks**, `FF4000`, 32 bytes each (up to 256 blocks): 4x4 name table words (tile number,
  palette, priority and flip bits), in rows of 8 bytes.
- **The RAM copy of the plane**, `FF0000`-`FF1FFF`: 64x64 name table words, rows of `$80`
  bytes. World (x, y) lands at row `(y / 8) mod 64`, column `(x / 8) mod 64`, so it's a
  512x512-pixel window that wraps. Video memory's plane is only 32 rows tall, so a RAM row
  `r` goes to video memory row `r mod 32`. The RAM copy is twice as tall as the screen's plane
  because it's also the map for terrain collision: rows are built 352 pixels below the top
  of the screen (128 below the bottom) when going down, and 128 above when going up, so
  objects a little off screen still find ground.
- **Terrain types**, `FF7800`, one byte per tile number (`000`-`7FF`).

Plane B is the same with layout `FF7400`, chunks `FF6800` (up to 32), blocks `FF3000` (up to
128) and a RAM copy at `FF2000`-`FF2FFF` that is 64x32 entries, the same size as its plane in
video memory.

How these get filled at a stage's start (probably by the list interpreter `0022DE` unpacking
into them) wasn't followed.

### The collision fields of an object

| Offset | Meaning |
|---|---|
| `21` (byte) | Which lists the object goes in. Bits 7, 5, 3, 1 use box 1; bits 6, 4, 2, 0 use box 2 (lists `B800`, `B8C0`, `B980`, `BA40`, `BB00`, `BBC0`, `BC80`, `BD40` in order of bit 7 down to bit 0). |
| `22` (byte) | Hits found this frame, one bit per role, cleared by `00B260` and again by `01ABC8` after the object's handler runs. |
| `23` (byte) | More collision state: which player touched it (bits 7, 6), and bits 3, 2, 4 used by the grab and damage cases. |
| `24`, `26` (words) | Vitality, and damage dealt. |
| `28`-`2B`, `2C`-`2F` (bytes) | Signed offsets of box 1 and box 2 from the position: top, bottom, left, right. |
| `30`-`36`, `38`-`3E` (words) | The boxes in screen coordinates, worked out each frame. |
| `40`, `42` (words) | The other object in the last hit. |
| `44` (word) | 0 or 4: whether the object uses the plain box and push-out or the routines at `012558`/`012574`. |
| `46` (byte) | For solids: which sides push. |
| `47` (byte) | Which sides touched a solid this frame. |

## 4. A frame, step by step

In play, `01F566` runs, among other things:

1. `01F6F6` moves the players, `A800` and every object in last frame's draw list by their
   velocities, and shifts the world-fixed ones against the camera's coming movement.
2. `00A630` moves the scroll and drawing positions by their velocities.
3. `00B188`, the collision pass: build the boxes and lists, then test the four pairings. The
   objects' handlers later in the frame read the results from bytes `22`, `23`, `40`-`47`.
4. The players, shots, stage script (`00391C`, which sets the camera's velocities and runs
   stage effects such as the airship's column scroll at `006396`) and other objects run.
   Objects call the terrain lookups as they move, and some call `001AB8`.
5. `001C32` builds the sprite table.
6. `00A37A` draws the background:
   - The scroll tables in RAM are refilled (`00A434`, `00A53E`).
   - Plane B: if `A93C` is nonzero, one row of 64 entries is built at `A92C` + `$E0` (down) or
     `A92C` (up) and queued. If `A938` is nonzero, one column at `A928` + `$180` or `A928` - `$60`.
   - Plane A columns: if `A930` is nonzero, a two-tile-wide column the full 64 rows tall is
     built at `A920` + `$180` (moving right: 64 pixels past the right edge) or `A920` - `$60`
     (moving left: 96 pixels past the left edge), and the 32 entries of that column that are
     in video memory's window are gathered and queued.
   - Plane A rows: if `A934` is nonzero, a two-tile-tall row is built at `A924` + `$160`
     (down) or `A924` - `$80` (up), and a single row is queued from the RAM copy at `A924` +
     `$E0` (the row just below the screen) or `A924` (the top row, behind the status bar).
     The row that goes to video memory is therefore one that was built into RAM 128 pixels
     earlier. On the airship (`A204` = 8 and `A98E` set) the row built is 44 tiles wide from
     `A920` + `$40` and the row queued is 32 tiles from column 8, because the airship's camera
     never moves sideways and its side strips are scrolled separately.
7. At the end of the frame `0012F4` and `00134A` queue the scroll tables, and in the next
   vertical blank `000D36` sends everything queued.

What goes to video memory each frame from this subsystem, while the camera moves:

| Transfer | Words |
|---|---|
| Plane A row | 64 (128 with `A95A` bit 5; 32 on the airship) |
| Plane A column | 32 (64 with `A95A` bit 4) |
| Plane B row / column | 64 / 32 |
| Block poke | 4 transfers of 4 |
| Horizontal scroll table | 2, or 512 in per-cell and per-line modes |
| Vertical scroll table | 2, or 40 in two-column mode |

These are name table entries. Tile graphics come from the loading jobs and objects, not
from here.

## 5. Where the time goes

Profiles in `scratch/prof/`, self cycles per finished game frame, measured from the
per-instruction counts with the start of the stretch taken away
(`scratch/background/ranges.py`, `ranges2.py`).

| Profile | `00B188` | of which boxes and lists (`00B260`) | of which solids (`00B6FA`, `00B764`, `00B78C`) | `00A37A` | `01F6F6` | terrain lookups | `00A630` |
|---|---|---|---|---|---|---|---|
| `ship_2p_flame` | 20,522 | 9,327 | 6,306 | 6,024 | 3,503 | 5,337 | 424 |
| `ship_2p_lightning` | 15,935 | 6,901 | 6,281 | 6,154 | 2,933 | 2,890 | 424 |
| `jungle_1p_force` | 8,224 | 4,329 | 999 | 3,977 | 2,958 | 4,024 | 424 |
| `jungle_2p_flame` | 8,899 | 5,741 | 66 | 1,425 | 2,995 | 5,243 | 424 |
| `mine_2p_flame` | 12,402 | 7,273 | 66 | 3,576 | 4,401 | 2,624 | 424 |
| `mine_2p_chaser` | 6,877 | 4,817 | 52 | 3,592 | 4,720 | 2,024 | 424 |
| `dice_2p_chaser` | 6,193 | 4,259 | 173 | 1,410 | 3,651 | 5,794 | 424 |

(The call tree's figure for `00A37A`, about 9,000 on the airship, includes vertical blank
interrupts that landed while it ran; the self time above doesn't.)

**Why `00B188` is twice as dear on the airship.** In `ship_2p_flame`, `00B260` ran 32 times
a frame and 20.2 of those objects had collision, against 15.5 and 8.7 in `jungle_1p_force`.
So the boxes and lists alone cost 5,000 more. Then the airship's deck is 7 or 8 platform
objects (kind `$290`, byte `21` = `$04`, list `BBC0`) and the players and enemies standing
on them (list `BB00`, about 6), so `00B6FA` made 44 box tests and 4.7 push-outs a frame
(about 410 cycles each), 6,300 cycles in all, where the jungle made 4.5 tests. Those two
account for 10,300 of the 12,300 difference. Enemies against shots (`00B532`) is the rest.

**`00A37A` per stage.** Almost all of it is building rows and columns:

| Profile | What drew | Calls in the stretch | Cost a call | Per frame |
|---|---|---|---|---|
| `ship_2p_flame` | plane A airship row (`009CA6` + its DMA) | 673 of 676 frames | 2,510 + about 800 | 3,215 |
| `ship_2p_flame` | plane B row (`00A130` + `00A1C8`) | 400 of 676 | 2,726 + 158 | 1,706 |
| `jungle_1p_force` | plane A column (`009E30` + `009EFC`) | 650 of 1,196 | 4,656 + 1,118 | 3,138 |
| `mine_2p_flame` | plane A column, two at a time | 259 of 642 | 4,656 + 1,690 | 2,560 |
| `mine_2p_chaser` | plane A column, and rows 54 times | 1,439 of 3,566 | 4,659 + 1,688 | 2,561 + 54 |
| `dice_2p_chaser` | plane A column | 224 of 3,574 | 4,730 + 1,014 | 360 |

The scroll table fills are 228-710 and the dispatch about 400.

**How much of the drawing is needed.** I played each stage for 100 seconds with the bot
(two players, flame, "right" style; `scratch/background/watch2.py`, `redundant.py`) and
counted, at each finished frame, whether the matching velocity was nonzero (a draw) and
whether the drawing position crossed a tile (8 pixels) or a block pair (16 pixels):

| Stage | Draws | Crossed 8 px | Crossed 16 px |
|---|---|---|---|
| Airship, plane A rows | 4,904 | 146 (3.0%) | 72 (1.5%) |
| Airship, plane B rows | 2,519 | 112 (4.4%) | 56 |
| Jungle, plane A columns | 805 | 102 (12.7%) | 51 (6.3%) |
| Mine, plane A columns | 2,071 | 472 (22.8%) | 285 (13.8%) |
| Dice, plane A columns | 836 | 112 (13.4%) | 56 (6.7%) |

On the airship the camera's vertical speed was below a pixel a frame for most of the run
(values such as `$0000BF00` and `$FFFFC100`), so a new tile row comes into view about once
every 30 frames, and the rows between are rebuilt and resent unchanged. I checked that
directly with `scratch/background/planediff.py`, which compares the RAM copies of the planes
between finished frames: on the airship, plane A's copy changed in 74 of 4,989 frames although
a row was built in 4,969 of them. The changes that weren't at a 16-pixel crossing were
whole 4x4 blocks away from the leading row, so probably block pokes.

**Other fixed costs.** `00A630` is 424 every frame. `00B1A6`'s setup and counts are 456.
`0012F4` and `00134A` queue the scroll tables for 548-560. The vertical blank hook is about 76
a video frame. The per-cell horizontal table DMA on the dice stage is 1 KB a frame (see 6.6).

## 6. What could be made faster

### 6.1 Build and send a row or column only when it's a new one

**Where:** `00A37A` and the entry stubs `00976C`-`0098A8` and `00A3B8`-`00A432`.

**Change:** keep, for each of the four kinds of drawing (plane A rows, plane A columns,
plane B rows, plane B columns), the block coordinates of the last thing built and the tile
coordinates of the last thing sent. When the velocity is nonzero, work out the position as now,
and skip the build if it's the same 16-pixel pair as last time (8 pixels for plane B, which
builds one tile at a time), and skip the DMA if it's the same tile row or column. The key has to
include the other axis too: a row build covers the whole 512-pixel width of the RAM copy, so
what lands there depends on the drawing x as well (`A920` / 32), and a column build depends on
`A924` / 32. Throw the remembered keys away on a full redraw (`00A692`, `00A6A2`, `00970C`,
`00973C`), when the screen changes, and whenever the map data at `FF3000`-`FF7FFF` is
rewritten (see the risks).

**Saving**, per finished frame, with the share of draws that would still happen taken from
my bot runs above (the profiled runs moved differently, so these are estimates):

- `ship_2p_flame`: the plane A row build is 2,499 a frame, and 1.5% of it would remain: 2,462
  saved. The row DMA side (`009830`, `009DBC`, `009DF0`, `009E0A`, about 620) with 3% remaining:
  600. The plane B row (1,613 build + 93 queue + about 70 of entry stubs) with 4.4% remaining:
  1,700. Each DMA not queued also saves `000D36` about 110 cycles (three `move.l` of 20, two
  `move.w` of 12, the compare and branch, and the transfer itself as the profile counts it), for
  about 1.6 entries a frame: 170. Less about 100 for the new checks. **About 4,800 cycles a
  frame, 3.8% of a video frame**, on the stage where the work runs to 105-113% of a frame.
- `jungle_1p_force`: column build 2,530 with 6.3% remaining saves 2,370; column DMA 608 with
  12.7% remaining saves 530; stubs and `000D36` about 100. **About 3,000.**
- `mine_2p_flame`: build 1,878 with 13.8% remaining saves 1,620; two-column DMA 682 with 13.8%
  remaining (it sends 16 pixels at a time) saves 590; about 120 more. **About 2,300.**
- `jungle_2p_flame` about 700, `dice_2p_chaser` about 340: the camera moved in fewer frames.

On real hardware the DMA saved is worth more than the profile shows: PicoDrive charged about
290 cycles for the 640-byte sprite table transfer, while a DMA in vertical blank in H40 moves
about 205 bytes per 488-cycle line, which would be about 1,500. BlastEm, the reference here,
would settle that.

**What could go wrong.** The repeated builds overwrite whatever else was written into the
leading row or column of the RAM copy, every frame. Three cases would now behave
differently:

- A block poke (`001AB8`) into the leading row or column. In the original it's undone the
  same frame in RAM (the poke happens during the objects, the rebuild after), while its own
  DMA still reaches video memory. With the change it would stay in RAM, so terrain collision
  there would change. Whether any object pokes 64-128 pixels off screen ahead of the camera
  is not known.
- The map data changing under a stationary row (stage code unpacking a new section into
  `FF4000`-`FF7FFF` mid-stage). The original picks the change up within a frame; with the
  change it would wait for the next crossing, and since the row sent to video memory is one
  built 128 pixels earlier, old tiles could then show. The keys have to be thrown away when
  that happens, which needs every writer of those areas found.
- Anything that writes plane A's name table in video memory directly without going through
  the RAM copy would no longer be overwritten off screen. None was found, but not every writer
  was checked.

**How to prove it.** Run the original and the changed ROM on the same inputs, given per
finished game frame (when `A280` goes up) rather than per video frame, since the changed ROM
will finish frames the original ran late. At every finished frame compare `FF0000`-`FF3FFF`
(both RAM copies), `FFA000`-`FFEFFF` apart from the DMA queue, the column buffer above
`F400` and the new variables, and the picture (the runner's `-c` frame checksums). Comparing
video memory itself would be stronger, but the harness can't read it yet. Run long stretches
of every stage, including the airship's climb, the mine's fast section (where `A95A` bits 4
and 5 are set) and the boss areas, which is where block pokes are used.

### 6.2 Copy tile pairs as longs in the column builders

**Where:** `009E9A`-`009ECC` (plane A column), and the gathering loops `009FB8`-`00A03A` and
`00A06A`-`00A11C`.

**Change:** the column builder copies each block's two tiles of a row as two `move.w`
instructions; the source pair and destination pair are adjacent words, so one `move.l` does
both. Per block: `move.w (a4),(a5)` (12) and seven `move.w d16(An),d16(An)` (20 each) is 152
cycles; one `move.l (a4),(a5)` (20) and three `move.l d16(An),d16(An)` (28 each) is 104. That
saves 48 per block, 768 per column (16 blocks), 4,656 down to about 3,890.

**Saving:** `jungle_1p_force` 650 columns in 1,196 frames, 417 a frame; `mine_2p_flame` 310.
After 6.1 only about 30. Worth doing only if 6.1 isn't.

**What could go wrong:** nothing in the result; both addresses are always even.

**How to prove it:** the RAM copy of plane A after each build is identical.

### 6.3 Skip refilling the scroll tables when nothing changed

**Where:** `00A53E` in two-column mode (airship), `00A434` in per-cell mode (dice).

**Change:** first, in two-column mode `00A53E` writes 40 entries 4 bytes apart (offsets 0 to
`$9C`), but the table sent to the VDP is 40 words, 20 columns for each plane, so only the first
20 of those stores (offsets 0 to `$4C`) reach the screen. The other 20 land in `FFEC50`-`FFEC9F`,
which nothing in play reads (the only reader found is the vertical blank hook for `F74A` = 8,
which isn't used in play). Dropping them saves 20 stores of 12 cycles, 240 a frame on the
airship. Second, keep the last value written and skip the remaining stores if it's the same:
the value (`A90C` - `A016`) changes only when plane B moves a whole pixel or the screen shakes.
The same can be done for the 28 stores of `00A434` in per-cell mode (336 of its 504 cycles on
the dice stage).

**Saving:** airship 240 for certain, and most of the remaining 240 when plane B is still; dice
stage up to about 330. The tables are still sent every frame, so the picture is the same as long
as nothing else writes those entries; the stage code writes only the other plane's entries.

**What could go wrong:** if some boss or screen does read `FFEC50`-`FFEC9F` in two-column mode,
dropping the extra stores changes it. Only `0015AE` was found reading there.

**How to prove it:** compare `FFE400`-`FFE7FF` and `FFEC00`-`FFEC4F` at every finished frame
(and `FFEC50`-`FFEC9F` separately, to see that only they differ).

### 6.4 The terrain lookup wrapper

**Where:** `00B94A`.

**Change:** `00B94A` saves three registers with `movem` (32 cycles), calls `00B95A` (18 plus
a `nop` of 4 and an extra `rts` of 16), and restores them (36): 106 cycles around a lookup of
174. A copy of `00B95A` written to work in `d2`, saving only what it has to (for example pushing
`d0` as a word and `a0` as a long, 40 cycles in all, and `d1` only on the flip path, which
20% of lookups take) would save about 60 cycles a call.

**Saving:** `ship_2p_flame` 10 calls a frame, 600; `jungle_1p_force` 12.2 calls, 730;
`dice_2p_chaser` 13.6 calls, 820.

**What could go wrong:** callers may rely on more than `d0`, `d1` and `a0` being kept, so the
copy must change only `d2` and the flags, exactly as `00B94A` does now. Some callers may test
the flags on return (`00BA4C` does `beq` straight after), so the last instruction that sets
them must be the same as in `00B95A`.

**How to prove it:** game RAM identical at every finished frame on all stages.

### 6.5 Small changes in `00B188`

`00B188` is already reasonably tight; most of its cost is about 290 cycles per object with a
box, rebuilt every frame because everything moves. What's there to take:

- In the four pairing loops, the box comparisons branch with `bxx.w`, 12 cycles when not
  taken; `bxx.s` is 8 and the targets are in range. In `ship_2p_flame` the loops made 59 (in
  `00B532`) and 62 (in `00B6FA`) untaken comparisons a frame: about 480 cycles saved. The
  same in `00B260`'s eight list tests, where the target is in range of a short branch: 34
  untaken a frame, about 140.
- `00B6FA` calls `00B764` for every object in `BB00` through a `bsr` (18) and a jump table to
  load four words (83 measured); doing the common case (word `44` = 0) in line with a test and
  a short branch costs about 68, saving about 33 a call, 5.9 calls a frame on the airship: 200.

That's about 800 on the airship and 300-500 elsewhere, all of it changing nothing but
timing (the comparisons have no side effects and their order is kept). Proof: game RAM
identical at every finished frame.

Reordering the four box comparisons so the one most often false comes first would save more
in some scenes, but which one that is differs by stage (on the airship the third comparison
in `00B532` rejected almost everything, on the jungle the first rejected 40% and the second
93% of the rest), so it isn't a clear win.

### 6.6 The horizontal scroll table DMA in per-cell mode

**Where:** `0012F4`.

**What happens:** in per-cell and per-line modes it sends 512 words, the whole 1 KB table.
Per-line needs 448 (224 lines), and per-cell only reads one entry pair every 32 bytes, the last
at offset `$360`. On real hardware 1 KB in vertical blank is about five lines, about 2,400
cycles of the 68000 held off the bus. Shortening the transfer to 434 words (per-cell) or 448
(per-line) would save about 370 or 300 cycles on hardware. It would leave the unused entries
in video memory stale, which doesn't change the picture but would show up in a comparison of
video memory, and if the game switches mode without rewriting the table the entries in
between would differ. Small, and needs care to prove; listed for completeness. A bigger saving
would need the per-cell table kept compactly in RAM and sent with the VDP's increment set to
`$20`, which means changing every piece of stage code that writes it.

### 6.7 `01F6F6`

Its loop over the draw list tests three bits of byte `02` one at a time with `btst Dn,Dn`
and `beq.w` (6 + 10 or 12 each). In `ship_2p_flame` it ran 29 records a frame at about 90
cycles each. A jump on the three bits together would save perhaps 20 a record, about 500 a
frame. Low priority.

## 7. Possible bugs and oddities

**Riders get the platform's velocity once for every piece they overlap.** In `00B6FA`,
each solid object that overlaps a rider pushes it out and then adds the solid's velocity to
the rider's position (`00B84E`-`00B85A` and the other three sides). The airship's deck is
made of separate pieces that touch edge to edge (sampled: one from x `$20` to `$C0`, the next
from `$C0` to `$140`, the same top, both moving at the same `$1C`). For a platform that's solid
only on top, `00B7A0` carries the rider when the rider's x is between the platform's left and
right edges inclusive, and the two pieces share the edge value `$C0`, so a rider whose x is
exactly `$C0` is carried by both. The second push-out moves it by nothing (it reads the rider's
updated box from memory), but the velocity is added again, so for that frame the rider moves
at twice the deck's speed. That's a one-pixel-wide spot, so it would show at most as a small
jump now and then; not seen in play. Also, the rider's box is loaded
into `d0`-`d3` once before the inner loop and not reloaded after a push, so later overlap
tests in the same frame use the box from before the push. How sure: the code is clear; the
effect on screen hasn't been looked for. How to see it: stand a player at x `$C0` on the
airship's deck with a RAM watch on its `14`-`17` and the platform's `1C`.

**Only one plane's per-cell or two-column scroll is filled.** `00A434` (per-cell and per-line
modes) and `00A53E` (two-column mode) fill plane B if its "stage fills it" bit is clear, and
plane A only when plane B's bit is set and A's isn't. If neither bit is set, plane A's entries
are never written by the engine. In every case seen, one plane's bit was set, so the code
probably assumes it. Harmless as far as seen.

**Terrain lookups wrap.** The terrain under an object is read from the RAM copy of plane A,
which only holds a 512x512 window around the camera: from what's built, roughly 100 to 160
pixels past each edge of the screen depending on which way it last scrolled, with older data
beyond that. An object farther
out than that reads the terrain of a place 512 pixels away. Objects that far off are usually
removed (bit 1 of byte `02`), so this probably never matters, but an object kept alive off
screen could fall through or stand on the wrong ground. Not seen.

**The block poke's choice of RAM half.** `001AB8` takes a plane address between `C000` and
`DFFF`, adds `$1000` when bit 8 of `A924` is set, and wraps it into the 8 KB RAM copy. The
DMA to video memory uses the address without that adjustment. So which of the two RAM rows
256 pixels apart gets the block depends on the camera as well as the caller. Whether that's
intended (callers giving a screen-relative address) or a mistake for callers whose address
already places the block in the 64-row copy (the airship's `005FD2` uses a table of
addresses covering all 64 rows) wasn't settled. If it's wrong, terrain collision and the
picture disagree for poked blocks in part of the screen.

**Drawing depends on the new velocity, not on movement.** The positions move in `00A630` at
the start of the frame, but the stage script sets the velocities later, before `00A37A`
looks at them. In a frame where the camera moved and the script then set its velocity to
zero, nothing is drawn. Because the next frame with any velocity rebuilds the current
row anyway, nothing is missed unless the camera is moved without a velocity. Not a bug as it
stands, but 6.1 has to keep the same behavior.

**Speed limits.** A row or column is built each frame at the current position only, so a
camera moving more than 16 pixels a frame (8 in one-row and one-column DMA mode) would skip
some. The mine's fast section switches to two rows and columns at a time (`A95A` bits 4 and
5), which suggests the designers knew. Not seen to fail.

**The airship builds more than it sends.** On the airship 44 tiles of each row are built into
RAM but only 32 (columns 8 to 39) are sent. The other 12 may be there for terrain collision;
if nothing reads them, about 27% of `009CA6`'s work is unused. Not checked.

## 8. Open questions

- How the map is loaded into `FF3000`-`FF7FFF` at a stage's start, and whether any stage
  changes it mid-stage. This matters for 6.1.
- Which objects call `001AB8` on each stage, where they poke relative to the camera, and
  whether any poke lands in the leading row or column. A log of `001AB8`'s `d1` against
  `A920`/`A924` would answer it.
- Whether `001AB8`'s RAM half (section 7) is right.
- Which bosses use H-blank effects (`F74A` nonzero in play), and what they cost. None ran in
  the profiled stretches.
- The roles of the eight collision lists are inferred from one airship sample (players,
  enemies `$37C`, enemy attack `$090`, flame shots `$178`, platforms `$290`) and from what each
  pairing does. The rest (grabbing in `00B3F8`, the `012558`/`012574` routines, what list
  `BD40` holds) wasn't followed.
- How much the DMAs saved in 6.1 and 6.6 are worth on BlastEm, which counts DMA time
  differently from the profiling core.
- What the airship's `A9A4` is (the middle columns' vertical scroll at `006396`, against
  `A994` for the sides).
