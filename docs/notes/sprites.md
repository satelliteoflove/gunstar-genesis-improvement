# Sprites, animation, and the video updates in vertical blank

## Summary

Every finished frame, `001C32` turns the objects that want drawing into a fresh copy of the
VDP's sprite table at `E000`, and the next vertical blank sends that copy to video memory by
DMA. Objects are sorted into 64 layers (byte `20` of the object) so that the front-to-back
order doesn't depend on the order the objects are processed in: each layer is a chain of
sprite entries, and at the end `001EA2` joins the chains, layer 0 first. Objects come in
three kinds as far as drawing goes: single-sprite objects (one entry, built from the record
itself by `001EE2`), multi-sprite objects (a list of pieces in ROM, `001F50`), and the two
players and the record at `A800`, whose pieces carry the ROM address of their tile graphics
so that the tiles can be streamed into video memory when the animation frame changes
(`002010`, `0020D6`, with `001B86` queuing the DMAs). Animation is stepped inside the
sprite builder for multi-sprite objects (`001DE4`) and the players (`001E10`). On the
vertical blank side, `000D36` sends the sprite table and the palette by fixed DMAs, then
every transfer waiting in the DMA queue, then two optional fixed sets of rows.

The whole of the sprite builder costs 13,000 to 26,000 cycles per finished frame, of which
about 4,300 is a fixed cost of emptying and joining the 64 layers whatever is on screen.
The rest is roughly 230 cycles for each sprite piece and 300 to 380 for each object.

Scripts written for this are in `scratch/sprites/` (see the end).

## Routines

Costs are cycles per finished game frame, from the per-instruction counts of
`scratch/prof/ship_2p_flame` (the heaviest stretch, 676 game frames) unless another profile
is named.

| Address | What it does | Runs | Cost |
|---|---|---|---|
| `001C32` | The sprite builder: players, `A800`, then the draw list, then the layer join. Includes its own dispatch loop `001C6E`. | once | 2,440 own (loop and dispatch) |
| `001CBA` | One player (`A400`, `A600`): animate, draw, queue new tiles if the frame changed. | twice | 390 |
| `001D1A` | The record at `A800`: the same with the `A800` flag rules. | once | 170 |
| `001DE4` | Steps the animation of a multi-sprite object (and of `A800`). | per object with byte 2 bit 5 | 107 (664 in `jungle_1p_force`) |
| `001E10` | Steps a player's animation. | twice | 300 |
| `001E6E` | Empties the 64 layers and sets the sprite count to the first free entry. Called by `01F566` before the objects run. | once | 1,790 |
| `001EA2` | Joins the layers into one chain (entered by a branch at the end of `001C32`). | once | 2,620 |
| `001EE2` | Writes one single-sprite object. | 11.4 | 3,390 (299 a call) |
| `001F50` | Writes the pieces of a multi-sprite object. | 7.9 objects, 29.7 pieces | 8,380 |
| `002010` | Writes a player's pieces and lists their tile sources. | 2 | 2,220 |
| `0020D6` | Same for `A800` (differs only in a mask, see Data). | 1 | 1,580 |
| `001B86` | Builds one DMA command in the queue (called per piece when a player's or `A800`'s frame changes, and by `00AEDA`, `00AFA6`-`00AFC4`, `01FF68`, `020034`). | 2 | 630 (314 a call) |
| `00222C` | Adds a fixed list of sprites from RAM to the layers (callers `01F41C`, `0394E0`-`03956E`). Not run in any profile. | | 0 |
| `0021E8` | A small animator for single-sprite objects (a table of 6-byte entries). Called by the players' shots. | 12 | 1,640 |
| `00219C` | The same animator, keeping the priority bit of word `0E`. | | |
| `000D36` | Vertical blank video updates (see below). | once | 2,240 (but see "DMA time") |
| `000F4C` | Writes VDP registers 1 to 18 from `F7D2`-`F7F4`. | once | 316 |
| `000F9C` | Writes register 0 from `F7D0`, clearing bit 4 (horizontal interrupt) unless `F755` is set. Runs on every vertical blank, late or not. | | small |
| `0012F4` | Queues the horizontal scroll table DMA: `F710` (normally `E400`) to VRAM `F000`, 2 words, or `$200` words when register 11 asks for line or cell scrolling. | once | 280 |
| `00134A` | Queues the vertical scroll DMA: `F714` (normally `EC00`) to VSRAM, 2 words, or 40 words in column mode. | once | 268 |
| `0018F8`, `001A10`, `001AB0`/`001AB8` | Other queue builders: strings of tile numbers, decimal numbers (digits from tile `$B5`), and 2-cell-wide blocks of four rows into the plane at `C000`. `0018F8` and `001A10` put their data in the queue's data area at `F70E`. | | |
| `00290C` | The background graphics loader's queue builder (interrupts off while it pushes). | | |

`002010`, `0020D6`, `001F50` and `001DE4` are called only from the sprite builder. The
overview's table names `0012F4` and `00134A` as the sprite table and horizontal scroll
queues; they are the horizontal and vertical scroll queues. The sprite table goes by a fixed
DMA inside `000D36`, and the second fixed DMA there is the palette, not a scroll table.

## Data

### RAM

| Address | What |
|---|---|
| `E000`-`E27F` | The sprite table copy, 80 entries of 8 bytes in the VDP's format: Y word, size byte, link byte, attribute word (priority, palette, flips, tile), X word. |
| `E300`-`E37F` | The palette copy sent every frame. |
| `BE00` (byte) | Next free sprite entry number. Set to `F756` (or 1 if that is 0) by `001E6E`. |
| `BE01` (byte) | `$50` minus `BE00`, written by `001EA2` and never read anywhere in the reached code. |
| `BE02` (word) | Address of the next free entry in `E000` (`E000` + 8 × `BE00`). |
| `BE04`-`BF03` | The 64 layers, 4 bytes each: a head word and a tail word. The head's low byte is the number of the layer's first entry (0 means empty). The tail is the address just past the layer's last entry, so its link byte is at tail − 5. An empty layer's tail is `BE0A` + 4 × layer, which makes tail − 5 the low byte of its own head: "link the last entry to the new one" and "set the head of an empty layer" are the same write. |
| `F744` | Set by `001E6E`, cleared by `001EA2`. `001C32` empties the layers itself only if it is 0, so a screen that empties them early (as play does, before the objects run) keeps whatever the objects added. |
| `F756` (word) | Number of fixed entries at the start of the table. 6 in play, set by `00A7CC`. |
| `ED00`, `F75A` | The draw list (object addresses) and its length, built by `018BE6` (players' shots first) and `01ABC8` (the object pool in order). |
| `A012` | Vertical screen shake, added to every sprite's Y unless the object's byte 3 bit 7 is set. `01F914` sets it from the shake timer `A010`, alternating sign each frame. |
| `F000`-`F3FF` | DMA queue commands, growing down from `F400`. `F70C` is the next free (lowest) address. |
| `F400`-`F6FF` | DMA queue data, growing up from `F400`. `F70E` is the next free address. |
| `F754` | Set by `00290C` when the background loader queues a chunk, cleared at the end of `000D36`. The loader waits for it before reusing its buffer, so it sends at most one chunk (512 or 1,024 bytes) per vertical blank. |
| `F755` | Palette on: when 0, `000D36` fills the whole palette with the colour at `FF28` instead of sending `E300`. |
| `F7D0`-`F7F4` | Copies of VDP registers 0 to 18. In play: H40 (`8C81`), sprite table at VRAM `F400` (`857A`), horizontal scroll at `F000` (`8D3C`), window at `D000`. |

The fixed entries 0 to 5 (set up by `00A7CC`): entries 0 to 3 are the two players' weapon
icons in the status bar (16×16 at line 8; `00AEEA` rewrites their attributes), and entries 4
and 5 are a pair at the top-left of the screen, 16×24, at X = 1 and X = 0. An entry at X = 0
masks every later sprite on its lines when an earlier sprite on the line wasn't at X = 0,
which is what entry 4 is for: no game sprite shows over the top 24 lines, the status bar.
`001EA2` links entry 5 to the first layer.

### The object record, as the sprite code reads it

| Offset | Meaning here |
|---|---|
| `02` (byte) | Bit 7: draw. Bit 6: multi-sprite (else single). Bit 5: step the animation with `001DE4` first. An object with bit 7 clear but bits 6 and 5 set is animated without being drawn. Byte 2 = 0 is skipped. Other bits aren't read here. |
| `03` (byte) | Bit 7: ignore the screen shake `A012`. For the players, bit 5 means "draw with `001F50`, no tile streaming". |
| `08` (long) | Multi-sprite: the piece list, or with byte 2 bit 5 the current animation entry. Single-sprite: byte 8 is the size, byte 9 an animation timer (used by `0021E8`), byte `0A` the X offset, byte `0B` the Y offset. Players: the base of the animation script. |
| `0C` | Multi-sprite: word, frames left in this animation entry (0 = start, negative = hold). Players: byte `0C` = offset of the current entry from the script base, byte `0D` = frames left (negative = hold). `0021E8`: word, offset into its table. |
| `0E` (word) | Attribute word: bits 15-11 (priority, palette, vertical and horizontal flip) are combined with each piece's; bits 10-0 are the base tile number. |
| `10`, `14` (words) | X and Y in sprite coordinates (128,128 is the top-left of the screen). |
| `20` (byte) | Layer × 4 (the low two bits are ignored). Lower layers are linked first, which on the VDP means drawn in front. |
| `DA` (word) | Players and `A800`: VRAM address their tiles are streamed to (`B800` and `BC00` for the players, `D800` for `A800` in the airship stage). |
| `DC` (long) | Players and `A800`: the piece list whose tiles were last streamed. |
| `E0`-... | Players and `A800`: the list of tile sources for the current frame, one long per piece. |

### Animation data

For a multi-sprite object with byte 2 bit 5 set, `08` points at an entry of 4 bytes: a word
offset from the entry to its piece list, and a word duration in frames. A duration of 0
marks a jump: the entry's offset word is then added to reach the entry to continue with
(this is how loops are written). A negative duration holds the frame forever. `001DE4`
counts the duration down (not while the game is paused, `F705` bit 7), moves `08` to the next
entry when it runs out, and returns the piece list of the entry it lands on, so the new frame
shows at once.

For the players, `08` is the base of a script of 4-byte entries: a word offset to the
piece list, a byte not read here, and a byte duration (0 marks a jump, with the word as the
distance). `001E10` keeps the offset of the current entry in `0C` and the count in `0D`.
When the count runs out it moves to the next entry but returns the old entry's pieces, so a
player's new frame appears one game frame after the count ran out. That is harmless.

`0021E8` (players' shots) uses a table of 6-byte entries: a long copied into bytes `08`-`0B`
(size, duration, X offset, Y offset) and a word copied into `0E`. A negative long means
"continue at the entry whose offset is in the long's low word". Duration `FF` holds.

### Piece formats

A multi-sprite piece (`001F50`) is 6 bytes:

- a word: bit 15 marks the last piece; bits 14-11 are XORed with the object's palette and
  flip bits (the object's priority bit is used as it is); bits 10-0 are a tile offset added
  to the object's base tile. The add is done after the XOR on the whole word, so a carry out
  of the tile number would reach the flip bits; that is the data's business.
- the size byte in the VDP's format (bits 3-2 width − 1 in cells, bits 1-0 height − 1),
- a byte that isn't read (the link is put in its place),
- a signed Y offset byte, then a signed X offset byte.

A streamed piece (`002010` for the players, `0020D6` for `A800`) is 8 bytes: the same
attribute word (`002010` keeps only bits 12-0 of it, so the players' pieces can't change
the palette; `0020D6` keeps bits 14-0), then a long whose top byte is the size and whose low
24 bits are the ROM address of the piece's tiles, then the Y and X offset bytes. The tiles
at that address start with a word giving their length in bytes.

### Flipping

With the object's horizontal flip bit set (bit 11 of `0E`), each piece's X becomes
X − offset − width, where width comes from the size byte, and the flip bit of the piece is
inverted by the XOR. Vertical flip (bit 12) does the same with Y and the height. So the
mirror line is the object's X (or Y) exactly. In `002010` and `0020D6` the formulas subtract
one more pixel, so the players and `A800` are mirrored about X − ½ instead. In the airship
stage `A800` is always flipped; no profile had a vertically flipped piece.

### What happens at the edges

Each entry's Y and X are checked against 0 to `$1FF`. A Y outside that range is replaced by
0. An X outside that range leaves the X as it is (masked to 9 bits) but sets the entry's Y to
0. Y = 0 puts the sprite above the visible area (visible Y is 128 to 351), so the entry
stays in the table and in its chain, hidden. An X of exactly 0 is changed to 1, so that no
object's sprite becomes a masking sprite. Sprites that are off screen to the left (X below
128) or right (X 448 to 511) are written normally.

### The 80-entry limit

Every writer checks the entry number before each entry and stops at `$50`. `001EE2` checks
before touching the layer. `001F50`, `002010` and `0020D6` first link the layer's tail to the
current entry number, then check per piece. When they stop partway through an object they
return without updating the layer's tail. The consequences are in "Possible bugs".

The objects that get dropped are whichever come last: the players and `A800` are drawn
first, then the players' shots, then the object pool in slot order.

### The DMA queue

Each command is 16 bytes: eight words for the VDP control port. Six set registers 19 to 23
(length and source) and 15 (auto-increment 2), in an order that depends on who built it, and
the last two are the address command with the DMA bit set. `000D36` sends them as three
longs and two words, so the final word comes from RAM, as the VDP requires. It starts from
the lowest address (`F70C`) and works up to `F400`, so commands run newest first. Then it
resets both `F70C` and `F70E` to `F400`.

Nothing checks the queue's size. The area cleared for it at stage start (`002DC8`) holds 64
commands (`F000`-`F3FF`) and 768 bytes of data. Below `F000` is unused-looking RAM, and at
`EE00` the `rte` that `001440` places there for the horizontal interrupt, which a queue of
96 commands would overwrite. The most seen was 35 commands (`watch.py`, stage 0) and 3,476
bytes queued in one frame (stage 2).

## A frame, step by step

In the vertical blank interrupt (`000BB2`), on a frame where the last one finished:

1. `000F4C` writes registers 1 to 18.
2. `000D36`, with interrupts off and the Z80 held off the bus the whole time: DMA 640 bytes
   from `E000` to the sprite table at VRAM `F400` (always all 80 entries); DMA the palette,
   128 bytes from `E300`, or fill it with one colour; send every queued command; if `A481` or
   `A681` is set, DMA three rows of 80 bytes from `B200` to the window plane at `D000` (the
   status bar) and clear both flags; if the word at `807A` is non-zero, DMA four rows of 80
   bytes from `9000` to plane B at `E500`-`E680` (never seen in a profile).

Then the frame's work runs (`01F566` during play):

3. `001E6E` empties the layers and sets `BE00`/`BE02` to entry `F756`.
4. The objects run. Object code may add fixed sprite lists with `00222C` and may queue DMAs.
5. `001C32`: `001CBA` for each player. With byte 2 bit 7 clear the player is only animated.
   Otherwise `001E10` steps its animation; if byte 3 bit 5 is set the pieces are drawn by
   `001F50`; otherwise `002010` draws them and, if the piece list differs from `DC`, `001B86`
   queues one DMA per piece, to consecutive VRAM from `DA`. Then `001D1A` for `A800` the same
   way (`001DE4` for its animation when byte 2 bit 5 is set, and `0020D6`). Then each entry of
   the draw list, dispatched on byte 2 as described above.
6. `001EA2` writes `BE01`, then walks the 64 layers: for each layer with a head, it writes
   the head into the link byte at the previous tail − 5 (starting with entry `F756` − 1) and
   moves to this layer's tail. At the end it writes 0 into the last link. It clears `F744`.
7. At the end of the interrupt, `0012F4` and `00134A` queue the scroll DMAs for the next
   vertical blank.

The table built in step 5 is sent at the next vertical blank, together with the tiles
queued for it, so a player's new frame and its tiles arrive together. On a late frame
`000D36` doesn't run, so a half-built table is never sent.

## Where the time goes

Per finished frame, from the per-instruction counts (`scratch/sprites/breakdown.py` and
`unit.py`). "Pieces" counts sprite entries written by the multi-sprite and streamed paths.

| | ship_2p_flame | mine_2p_flame | ship_2p_lightning | jungle_2p_flame | dice_2p_chaser | jungle_1p_force |
|---|---|---|---|---|---|---|
| Sprite builder, all | 22,230 | 24,200 | 19,760 | 14,370 | 13,630 | 13,200 |
| Layer empty + join (`001E6E` + `001EA2`) | 4,410 | 4,380 | 4,390 | 4,330 | 4,330 | 4,330 |
| Dispatch loop | 2,440 | 2,750 | 1,850 | 1,820 | 1,710 | 1,420 |
| Single sprites (`001EE2`) | 3,390 | 3,540 | 1,730 | 3,340 | 3,910 | 2,030 |
| Multi-sprite (`001F50`) | 8,380 | 10,900 | 8,390 | 2,800 | 1,610 | 3,980 |
| Players, `A800`, animation steps, `001B86` | 5,400 | 4,430 | 5,190 | 3,870 | 3,850 | 3,230 |
| Draw-list entries | 29.3 | 29.8 | 20.3 | 21.3 | 19.3 | 12.5 |
| Single sprites | 11.4 | 11.9 | 5.8 | 11.2 | 13.1 | 6.8 |
| Multi-sprite objects / pieces | 7.9 / 29.7 | 10.9 / 34.0 | 8.0 / 29.8 | 3.1 / 8.8 | 1.6 / 5.3 | 5.3 / 12.7 |
| Player pieces, `A800` pieces | 7.5, 5.0 | 10.6, 0 | 6.8, 5.0 | 7.5, 0 | 7.3, 0 | 4.3, 1.6 |
| Sprites in the table (incl. the 6 fixed) | about 60 | about 62 | about 53 | about 33 | about 32 | about 31 |
| `000D36` (as profiled) | 2,240 | 1,630 | 2,360 | 1,800 | 2,080 | 1,670 |

The "all" row excludes `001E6E` (called from `01F566`, not from inside `001C32` during play)
but includes it in the layer row. `calltree.py --root 1c32` gives 23,620 for
ship_2p_flame, of which about 415 is vertical blank interrupts landing inside it; that
leaves about 1,000 more than the per-instruction sum, a difference I couldn't explain (the
two agree within 100 for mine_2p_flame).

Unit costs, the same in every profile:

- A multi-sprite piece: 228 cycles unflipped (`001F98`-`002008`), about 264 flipped
  horizontally. The ship_2p_flame average was 227.5, mine_2p_flame's 255.5 (some flipped).
- A multi-sprite object: 108 of dispatch plus 204 in `001F50` before and after the pieces.
- A single-sprite object: 78 of dispatch plus 299 in `001EE2`: 377 for one 8-byte entry.
- A draw-list entry that isn't drawn (byte 2 = 0): 50. There were 10 a frame in ship_2p_flame.
- A player piece 244, an `A800` piece 262 to 276; 204 per player call.
- A queued tile DMA: 314 in `001B86` plus about 40 in the caller's loop. 2 a frame in
  ship_2p_flame (a player changes frame about every other game frame).
- The layer join: 38.7 a layer, so 2,480 for the 64 even when 8 are in use. Emptying: 26.1 a
  layer, 1,670.

Measured over whole stretches with `watch.py` on BlastEm (two players, 70 s each), the table
held 30 to 50 sprites on average and at most 48 to 77; in the mine stage (stage 1) it reached
80 in 1 to 34 frames out of every 9,000 (five 150-second runs). Only 5 to 11 of the 64
layers were in use in any frame: layers 0, 4, 24, 30-34, 36, 39-44 and 52. In play the
players are in layer 32.

### DMA time

A DMA from 68000 memory stops the 68000 until it finishes. By Sega's figures (not measured
here), in H40 a DMA to VRAM moves about 205 bytes per line in vertical blank and 18 per line
during the picture, and a line is 488 68000 cycles, so about 2.4 cycles a byte in vertical
blank. Each finished frame sends 640 (sprite table) + 128 (palette) bytes, plus the queue,
which averaged 360 to 1,390 bytes in the `watch.py` runs and peaked at 3,476. That is about
1,800 cycles of stopped processor for the fixed part and up to 10,000 at the peak, still
inside the 38 lines of vertical blank (about 7,400 bytes), so nothing spills into the
picture in what was seen.

The PicoDrive profiling core charges much less than that: 290 cycles on the instruction that
starts the sprite table DMA (`000D80`), 105 for the palette (`000DD6`), about 120 for each
queued command (`000DF0`). Separately, the per-instruction totals in each profile account
for only 97% of the video frames they cover (124,000 to 124,500 of 127,856 cycles per video
frame), so about 3,500 cycles a frame are charged to nothing. Whether that gap is the DMA
time, and what BlastEm (the reference for late frames) charges, I haven't determined. It
matters for the last candidate below.

## What could be made faster

Savings are per finished frame in ship_2p_flame unless stated, from the standard 68000
instruction timings (which the profile's per-instruction averages match) times the
execution counts above.

### 1. Split the piece loops by flip, and tighten them (`001F98`-`002008`, `002058`-`0020CE`, `00211E`-`002194`)

Each piece currently tests the vertical flip bit (`btst` 10 + branch 10), jumps through
`a0` to the X code for the horizontal flip case (8), copies the size word to `d1` for the
vertical flip case even when not flipped (4), and masks X with `andi.w #$1FF` (8) after a
range check that already guarantees it (except for out-of-range X, which can keep its own
path). Four copies of the loop, chosen once per object from bits 11 and 12, remove the test,
the jump and the copy; a branch on "out of range" taken only in the rare case saves 2 on each
of the two range checks; `tst.w` replaces the `andi` for the X = 0 check (4); and in the
loops without vertical flip `d1` is free to hold `$7FFF`, so `and.w d1,d0` replaces
`andi.w #$7FFF,d0` (4). By my count the unflipped piece goes from 228 to 184 cycles,
and a flipped one saves about 40 (the horizontal-flip code needs `d1`).

- `001F50`: 44 × 29.7 = 1,310. In mine_2p_flame 44 × 34.0 = 1,500.
- `002010` and `0020D6` loops: about 40 × (7.5 + 5.0) = 500.
- Putting `001F50` inline in the dispatch loop removes the `bsr` and `rts`, 34 an object:
  34 × 7.9 = 270. (The two `swap`s that park the loop count in the top of `d2` would stay,
  since `001F50` uses every data register.)

Total about 2,100. What could go wrong: the four copies need about 300 bytes more ROM, and
the 1 MB ROM has little free space (the largest run of `$FF` is 1,268 bytes at `07FB0C`,
not confirmed unused), so this may depend on extending the ROM. The output stays the same
only if the out-of-range X path keeps both the Y clear and the masked X. Proof: see "How to
show it's the same" below.

### 2. Make the layer join cheaper (`001EA2`)

The join loop spends 36 cycles on each empty layer (`move.w (a0)+` 8, taken `beq` 10,
`addq` 8, `dbra` 10). Unrolled eight times with displacements (`move.w d16(a0),d0` 12 and a
taken `beq.s` 10, then `lea 32(a0)` and `dbra` once per eight), an empty layer costs 22
and a used one 44: 64 × 22 + 9.4 × 22 + 8 × 18 = 1,760 against 2,480, saving about
700 (about 860 with full unrolling, at a cost of about 770 bytes). The output is the same
bytes in the same order.

### 3. Don't empty layers that were never used (`001E6E`)

Emptying writes 64 longs every frame (1,670). Two ways:

- Local: unroll the loop eight times (`move.l d0,(a0)+` 12 and `addq.w #4,d0` 4, then
  `dbra`): 64 × 16 + 8 × 10 = 1,100, saving about 570. Same bytes in RAM at every point.
- Structural: have `001EA2` put each used layer back to its empty state as it walks
  (`move.l #empty,d16(a0)`, 24 cycles, about 9 a frame: +220), and have `001E6E` skip its
  loop when a flag says the layers are already clean. The flag would be set by `001EA2` and
  cleared by `001E6E` itself after deciding, so two calls to `001E6E` in a row, or a screen
  that adds sprites and then leaves before `001C32`, still get a full empty. The flag should
  live inside `BE00`-`BFBF` (for example at `BF04`, which nothing in the reached code reads
  or writes), so the stage-start clear at `002D18` also marks the layers dirty. Saves about
  1,670 − 220 − 40 = 1,400. What could go wrong: something that reads or writes the layers
  between the end of `001C32` and the next `001E6E` would see empty layers instead of last
  frame's; nothing in the reached code does, but the 2 MB of unreached code hasn't been
  checked. RAM `BE04`-`BF03` and the flag byte will differ from the original between frames,
  so comparisons have to leave them out or look only right after `001E6E`.

Options 2 and 3 together save about 2,100 (structural) or 1,300 (both local).

### 4. Write single sprites inside the dispatch loop (`001C7A`, `001EE2`)

A single sprite costs 377 cycles. Putting `001EE2`'s body in the loop removes the `bsr`,
`rts` and `bra` (44); the range checks can branch on the rare case (2 each); `tst.w`
replaces `andi.w #$1FF` for the X = 0 check (4); and keeping the shake `A012` in a spare
register for the whole of `001C32` (`a6` is unused there, but its caller's value would have
to be saved) saves 8 on each object's `add.w $A012.w`. About 73 a sprite: 73 × 11.4 = 830
(960 in dice_2p_chaser). The register for `A012` also saves 8 per multi-sprite object and
player call, about 90 more. Risk and proof as for 1.

### 5. Cheaper tile DMA commands (`001B86` and its two loops)

Each queued tile transfer costs about 354 cycles, of which the `jsr`/`rts` is 36 and much of
the rest is shifting and masking that could be folded (the source and destination advance
predictably from piece to piece). Perhaps 150 a transfer saved: 300 a frame in
ship_2p_flame. Small; worth doing only alongside 1.

### 6. Send only the used part of the sprite table (`000D36`)

The sprite table DMA always sends all 640 bytes. Entries from `BE00` up aren't in the chain
(when the table isn't full), so sending `BE00` × 8 bytes would show the same picture. With
50 entries in use on average (stage 2), that is 240 bytes fewer, about 570 cycles by Sega's
rate, 380 at 60 entries. None of this shows in the PicoDrive profiles, so the saving has to
be measured on BlastEm before it's worth anything. The VRAM contents past the chain would
then differ from the original (stale entries), so proof would be by comparing pictures and
the chained entries, not VRAM bytes. `BE00` must be read at the right moment (it's the count
from the last finished `001C32`), and the overflow case below must still send everything it
links to.

### Ideas looked at and not recommended

- Caching each object's entries between frames: entry numbers and links shift whenever an
  earlier object changes its piece count, most drawn objects move every frame, and checking
  "unchanged" (position, frame, attributes, shake, layer) costs about as much as building.
- Dropping objects with byte 2 = 0 from the draw list: 50 cycles each, but the list is also
  read by `00B250`, so it belongs to whoever owns the list.
- Not writing off-screen pieces: about 230 cycles each, and 7 to 10 hidden or horizontally
  off-screen entries a frame on average in the `watch.py` runs (up to 25), so 1,500 to
  2,300 cycles. It also
  frees table space and reduces dropout (see bug 2). But it changes the table, so it's a
  change in behaviour for Chris to decide on, not an optimization.
- Writing only the changed VDP registers in `000F4C` (316 cycles a frame) or skipping an
  unchanged palette DMA: the tracking costs about what it saves.

All the identical-output candidates together come to about 5,000 to 5,500 cycles a frame in
ship_2p_flame, about 4% of a frame and about 23% of the sprite builder.

### How to show it's the same

Run the original and the changed ROM from the same saved state with the same inputs, and
after each finished game frame (each time `A280` goes up with `F704` = 1) compare
`E000`-`E27F`, the queue `F000`-`F6FF` with `F70C` and `F70E`, `BE00`-`BE03`, and the
animation fields of every drawn object (`08`-`0D`, and for the players and `A800` `DC` and
the `E0` list). For candidates 1, 2, 4 and 5 all of RAM should match; for 3 (structural)
everything except `BE04`-`BF03` and the flag byte. A faster ROM will be late on different
video frames, so the inputs must be chosen per game frame (by `A280`), not per video frame,
or the two runs drift apart for reasons that have nothing to do with the change. Cover
flipped objects (mine stage), the table filling up (mine stage, or raising `F756` as
`overflow_test.py` does), and tile streaming (players changing frame, `A800` in the airship).

## Possible bugs and oddities

1. **A full table can cut off every layer behind the point where it filled.** In `001F50`,
   `002010` and `0020D6`, the link to the object's first entry is written into the layer
   before the "table full" check, and a partly written object doesn't update the tail. If
   the layer was empty, its head becomes the entry number the object started at (or 80, if
   the table was already full), while its tail still points at the layer itself. `001EA2`
   then links the previous layer into this one and carries on from the layer's own head, so
   the chain runs into the partly written object's entries, whose last link is 80, or
   straight into 80. Entry 80 doesn't exist (the table is 0 to 79), so the VDP stops there or
   reads past the table; every layer after that point is lost for the frame. Sure from the
   code, and confirmed by forcing it: `overflow_test.py` raises `F756` to 72 in the airship
   stage, and RAM shows empty layers 34, 40 and 41 with head 80 and entry 79 linking to 80,
   and in one frame the player in layer 32 unlinked. `001EE2` checks before linking and
   doesn't have the problem, and when the layer already had entries the walk overwrites the
   bad link, so nothing goes wrong then. In natural play the table filled a handful of times
   in the mine stage without this happening; whether it can happen depends on an object in
   an otherwise empty layer being drawn after the table fills. What it would look like:
   for one frame, everything behind that layer (enemies, explosions, players if behind)
   blinks out, rather than only the objects that didn't fit.
2. **Off-screen pieces still take part in the per-line limits.** Pieces off the left or
   right of the screen (X 0 to 127 or 448 to 511) are written normally, and the VDP's limits
   of 20 sprites and 320 pixels per line count them like any other. A simulation of those
   limits over the chain in `watch.py` (taking the chain order, ignoring the masking pair)
   found that about a third of the visible sprite-lines dropped would not have been dropped
   without the off-screen pieces: 58,000 against 38,000 sprite-lines in 70 s of the mine
   stage (922 of 4,120 frames affected), 18,100 against 12,400 in the jungle (277 of 4,143
   frames) and 9,700 against 5,900 in the airship (241 of 3,644 frames). Probably; the
   simulation is mine, not the hardware's. Hidden entries (Y = 0) don't count against
   the line limits but do use up the 80 entries.
3. **No flicker.** Nothing rotates the order from frame to frame, so on an overloaded line
   the same sprites, those in the highest-numbered layers, vanish every frame. A design
   choice, noted because it explains how dropout looks.
4. **The players and `A800` are mirrored one pixel off from everything else.** `002010` and
   `0020D6` subtract width + 1 when flipped where `001F50` subtracts width (and height + 1
   for vertical flips). Probably deliberate, to mirror around a centre column.
5. **The DMA queue runs newest first and has no limit.** Two transfers to the same place in
   one frame would land in the opposite order to how they were queued. Not seen to matter.
   Past 64 commands the queue leaves its cleared area, and at 96 it would overwrite the `rte`
   at `EE00` used for the horizontal interrupt. The most seen was 35.
6. Smaller things: `BE01` is written every frame and never read; the stage-start clear at
   `002D68` clears 624 bytes of the 640-byte table (entries 78 and 79 are left alone), which
   does no harm since unlinked entries aren't shown. In `001D1A` bit 5 of byte 2 means
   "animate", while in `001CBA` bit 5 of byte 3 means "draw without streaming"; the two
   tests look alike in the code and are easy to confuse.

## Open questions

- How much 68000 time BlastEm charges for the vertical blank DMAs, and what the 3% of each
  video frame that the PicoDrive profiles don't attribute is. This decides whether
  candidate 6 is worth anything and how much of the frame the DMAs really take.
- Whether bug 1 happens in natural play, for example in boss fights or stages 5 to 7, which
  haven't been measured.
- What the record at `A800` is. In the airship stage it is kind `$2A4`, in layer 4, five
  pieces, always flipped, tiles at VRAM `D800`; in the jungle stage it was empty.
- Whether `BF04`-`BFBF` (cleared with the sprite area, never named in the reached code) is
  really free, for the flag in candidate 3.
- Where the extra code would go: the ROM is full apart from a few small runs of `$FF`.
- Why `calltree.py` gives about 1,000 cycles more for `001C32` than the per-instruction sum
  in ship_2p_flame.

## Scripts in `scratch/sprites/`

- `range.py PROFILE START END`: per-instruction counts for an address range, less the
  profile's start-of-stretch file.
- `breakdown.py PROFILE...` and `unit.py PROFILE`: the tables in "Where the time goes".
- `watch.py STAGE SECONDS [--players 2] [--weapon flame] [--style right] [--seed N]`: plays
  on BlastEm and, on each finished frame, follows the sprite chain in `E000`, counts entries,
  sprites per line, off-screen and hidden entries, used layers and the DMA queue, and
  simulates the per-line limits.
- `overflow_test.py [FIRST]`: raises `F756` to fill the table early and prints the layer
  heads and link bytes.
- `peek_records.py`, `regs.py`: the player and `A800` records and the VDP register copies.
