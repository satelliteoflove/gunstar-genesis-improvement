# Bugs and oddities in the original game

Things noticed while reading the code or running the game. Nothing here has been fixed.
Each entry says what was seen, where, how sure we are, and what a fix would involve, so that
it can be decided on later.

## Oddities (not bugs)

### A CPU meter that can't be switched on

- **Where:** `0013A0`-`001414` draw it; `01F8EC` would toggle it.
- **What:** with bit 7 of `F746` set, the game flicks the backdrop color through its 16
  values on the scanline where the frame's work ends. It shows as a short streak of colors,
  and how far down the screen it sits is how much of the frame the game used. The routine
  that toggles the bit (pause, then a button) is never called: the play screen calls the
  `rts` just before it.
- **How sure:** read from the code, and confirmed by setting `F746` to `$80` in a running
  game: the streak appears.

### An input recorder

- **Where:** `00F29A`, switched on by `FF27`.
- **What:** code that records the pad as run-length pairs, presumably how the demos were made.
- **How sure:** read from the code. Whether the released game can reach it hasn't been checked.

## Bugs

Each is described in full in the subsystem's notes; this is the list to decide from.

### Seen happening

**Grabbing in mid-air with fire held is handled as a ground grab.** (`docs/notes/players.md`)
- **Where:** `00F830` sends only states `18`, `1C` and `28` to the air grab. States `20` and
  `24` (jumping or falling with fire held) fall through to the ground grab.
- **What happens:** the player stops dead in mid-air and falls straight down, and the grabbed
  target is pulled to the holding position and then dropped instead of thrown.
- **How sure:** reproduced between two players (`scratch/players/probe6.py`); the same move
  from a plain jump works (`probe7.py`). Not tried against an enemy.
- **A fix would be:** sending the two missing states to the air grab. Small.

**A full sprite table can cut off every layer behind the one that overflowed.**
(`docs/notes/sprites.md`)
- **Where:** the multi-sprite writer `001F50` and the players' writers link an object into
  its layer before checking that the table has room.
- **What happens:** if the 80-entry table fills partway through an object and that object's
  layer was empty, the chain of sprites ends at entry 80, which doesn't exist, and everything
  in the layers behind it isn't drawn that frame.
- **How sure:** confirmed by forcing the table to fill early (`scratch/sprites/overflow_test.py`).
  The table did fill in normal play on the mine stage, but not in this way, so it hasn't been
  seen to happen by itself.
- **A fix would be:** checking for room before linking. Small.

### Read from the code, not seen happening

**Special sound effects can never start.** (`docs/notes/sound.md`) The tests in `065BC8`
leave no sound number that reaches the loader at `065EEC`, which ran 0 times in every
profile. Sound `E0` plays a drum sample instead, and the eight tracks kept for these effects
are checked every call for nothing. Whether any sound was meant to play this way and doesn't
isn't known.

**A pitch envelope that reaches its end leaves the wrong frequency.** (`sound.md`) The note
is keyed off and then frequency `$0083` is written, so the tail of the note would drop in
pitch. It didn't happen in the logged runs.

**Sound command `E9` looks broken.** (`sound.md`, `068708`) It branches on flags that weren't
set and uses the wrong address register. No song used it in any profile.

**The muzzle flash can wipe a hit spark.** (`players.md`) `018B08` writes the flash into its
slot (`C320` or `C6E0`) without checking, and hit sparks search for a free record starting
from that same slot.

**A chaser shot can follow something that isn't its target any more.** (`players.md`) It
keeps a pointer to its target's record, and nothing checks whether the record has been
reused by another object. The same is true of other pointers between records (`objects.md`).

**In two-player games a fast shot might pass through a thin target.** (`players.md`) Each
player's shots only collide on alternate frames. Whether that changes damage in practice
hasn't been checked.

**A player on the seam between two airship deck pieces gets the deck's movement twice.**
(`background.md`) Both platform objects push the rider in the same frame. Not seen on screen.

**Ground tests wrap around.** (`background.md`) The copy of the map that ground tests read is
512 by 512 pixels and lookups wrap, so an object far enough off screen reads ground from
512 pixels away.

**Sprites off the sides still count against the limit per line.** (`sprites.md`) They're
written to the table and the hardware counts them, which probably accounts for about a third
of the sprites that drop out. There's no rotation either, so the same sprites vanish every
frame.

**An object deleted off screen stays in the draw list for the rest of the frame.**
(`objects.md`) If its record is reused later in the same walk, the new object is drawn,
moved and collided once before its own code has run. No visible effect seen.

**The spawner's fallback search looks in the wrong place.** (`objects.md`, `01AD9A`) It
carries on from where the failed search stopped, so it only checks one record past the
range. Harmless as far as could be seen.

**Player 2's ship in the space shooter can't be hurt by enemy attacks.** (`shooter.md`)
At `00B50E`, a hit on kind `$540` (player 2's ship) skips the loss of vitality. In a 70
second run without topping up vitality, player 1 lost 147 and player 2 lost nothing, though
player 2 was marked as hit in 11 frames. The test for that kind is explicit, so it may be
deliberate; the branch it takes also lets every attack overlapping player 2 in a frame
register, where a normal player takes only the first. Seen in a run.

**A stage-list enemy is lost for good if its part of the pool is full** when the camera
reaches it. (`objects.md`) Not seen happening.

**Which sound effects are heard depends on slowdown.** (`sound.md`) Only one new sound
starts per call of the driver, and the extra call on a late frame takes one from the queue
early. Not a fault as such, but it means a faster game will sound slightly different in
busy moments.

