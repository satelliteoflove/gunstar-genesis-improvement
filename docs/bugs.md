# Bugs and oddities in the original game

Things noticed while reading the code or running the game. One has been fixed, on Chris's
decision (2026-11-21): "A sample ending can put 0 in an FM register", by
`patch/sample_end.s`. Nothing else here has been. Each entry says what was seen, where, how
sure we are, and what a fix would involve, so that it can be decided on later.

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

### A sound number with nothing behind it

- **Where:** sound `F3`, the last but two of the sample numbers the driver accepts.
- **What:** asking the driver for it (by writing `F3` into its queue at `F80A`) sends the Z80
  to read a sample from the video chip's addresses. BlastEm stops with an error, and a real
  console would likely hang. `F4` and `F5` play. Nothing in the game was seen asking for it.
- **How sure:** seen in `tools/harness/soundtest.py`, which leaves the number out.

### Two stage select routines that nothing calls

- **Where:** `01EEE8` and `01EF14`, among the stage select's code.
- **What:** the first sets the chosen stage's checkpoint word (`A212` + 2 x stage) to 4 if a
  button (bit 4 of the pads' new presses, `F706`/`F707`) is down, so the stage would start at
  its checkpoint. The second adds 16 to the stage number (capped at 24) if bit 6 is down,
  which would start one of the three later stages. They look like leftover debug options.
- **How sure:** read from the code. No `bsr`, `jsr`, `jmp` or long pointer to either was found
  in the ROM, but a computed jump could still reach them. `docs/notes/stages.md`, section 7.

### Loads that hold the game for one or two seconds

- **Where:** entering and leaving each room of the dice palace (40 to 63 video frames), the
  space stage's boss rush room (115), the end of the space shooter's boss (52), the final
  battle's blue room (71).
- **What:** one frame of game runs for that long, so the picture stands still (usually on a
  black or faded screen). The boss rush room's is mostly a delay loop (next entry). The others
  are probably graphics being unpacked inside the frame rather than in the background loop.
  They aren't slowdown in play and aren't counted as such in the survey.
- **How sure:** measured (`docs/notes/stages.md`, section 5); only the boss rush room's cause
  was looked for.

### Two delay loops in stage code

- **Where:** `05DBCC`, in the handler of the boss on the final battle's ledge (kind `564`),
  and `007EB6`, in the space stage's script.
- **What:** the first counts `D7` down from `$6000` doing nothing, about 246,000 cycles, in
  every frame of the boss's fall once it's beaten: 84 frames of game at a third of normal
  speed, 40 late frames a second for four seconds. It looks like a slow-motion effect. The
  second is a loop of 65 by 16,385 turns, about 83 frames' time, run in one frame just before
  the boss rush room is set up, on a still screen.
- **How sure:** both read from the code and seen in profiles (`docs/notes/stages.md`,
  section 6). That the first is meant as slow motion is a guess from how it's written.
- **What could be done:** the first is part of how the game plays, so probably left alone.
  The second could be shortened, but it would shorten a pause the player sees.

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

**The Empire's base doesn't use its checkpoint.** (`docs/notes/stages.md`)
- **Where:** the base's setup at `006F66` copies its checkpoint word `A21A` into `A206` and
  then sets the stage up from the beginning either way. Every other stage's setup branches on
  that word to start at its checkpoint. The base's script still sets the word, at `00734A`
  (step `2C`, camera x `1500`).
- **What happens:** starting the base with the word set to 4 played exactly as starting it
  without: the same steps on the same frames, to the end of the stage. So a continue after
  the base's checkpoint probably sends the players back to the start of the stage.
- **How sure:** the start was seen; the continue wasn't tried. It may be deliberate.
- **A fix would be:** a checkpoint setup for the base like the other stages', which would need
  the camera position, spawn list position and script step for that point. Medium.

**A sample ending can put 0 in an FM register.** (`docs/notes/sound.md`) **Fixed** by
`patch/sample_end.s`.
- **Where:** the Z80's sample player, at `0156` in its program (the program is copied from
  `0666B4`), where a sample that has played out turns the sample channel off (register `2B`).
- **Background:** a write to the YM2612 is two writes, the register's number and then its
  value. The Z80 plays the drum and voice samples and the 68000 plays everything else, and
  the 68000 stops the Z80 whenever it wants the chip. So that it never stops the Z80 between
  the two halves of a write, the Z80 sets a flag (`1FFD`) around each of its writes, and the
  68000 lets the Z80 run on and tries again if it finds the flag set (`06639E`).
- **What happens:** the Z80 leaves the flag out in this one place. If the 68000 takes the
  chip between the two halves, it writes its own registers, and when the Z80 runs again its
  value, 0, lands in whichever register the 68000 wrote last. That is usually the low byte
  of a channel's frequency, so a note goes flat by up to a couple of semitones. It can also
  be a channel's stereo setting, which silences the channel, or an operator's level. The
  register stays wrong until the driver next writes it: a frame for a track with vibrato,
  the rest of the note or longer for others. The sample channel is also left switched on
  until the next sample ends.
- **How sure:** seen on BlastEm with the original ROM. Playing song `99`, 597 frames in,
  register `A2` went to 0 for a frame while `2B` stayed at `80`; song `84` did the same to
  `A0` at frame 966. `tools/harness/soundtest.py` recognizes it. It struck twice in about
  nine minutes of music in that test. Real hardware wasn't tried, but nothing here depends
  on the emulator: the window is the two Z80 instructions between the writes.
- **Why it matters to the patch:** the sound driver change (`patch/sound.s`) skips writes that would give a register the value it already has. With
  this bug in the game, the copy the patch keeps of a register can be wrong, and then a
  skipped write is one that would have repaired it. In the test, one stray 0 in a channel's
  stereo register lasted 150 frames with the change, where the original's strays lasted one.
  The change makes strays rarer, since the 68000 takes the chip less often, but each can
  last longer.
- **The fix:** the same flag around this write as around the others. The Z80's program has
  no room to spare, so the guarded write goes in the Z80's RAM just past the program
  (`1F28`) with a jump to it from `0156`, both put there when the driver loads the program
  (a hook at `0662A2`). In 55 minutes of sound in `tools/harness/soundtest.py` the original
  was struck five times and the fixed ROM never, and everything else the chips were told
  was the same.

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

