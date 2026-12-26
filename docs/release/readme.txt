Gunstar Heroes (Genesis) Improvement Patch
Version 1.1
by Christopher Childress (satelliteoflove)


ABOUT
-----

Gunstar Heroes puts a lot on the screen, and with two players the Genesis
can't always keep up with it. When a frame's work takes too long, the game
slows down. Playing alone you'll rarely see it. With two players it happens
through much of the game, most of all with the flame weapon, and in the
worst boss fights half of the frames ran late.

This patch makes the game's own code do the same work in less time, so that
it slows down far less often. It is mostly an improvement for two-player
games. With one player the original only slows down in a few places, and
while the patch takes most of that away too, you may not notice the
difference.

It doesn't change how the game plays. Enemies, weapons, damage, the stages
and the bosses are all as they were.


WHAT'S BEEN IMPROVED
--------------------

  - The scrolling background is only rebuilt and sent to the video chip when
    a new row or column comes into view, not on every frame the camera moves.
  - The sound driver no longer writes values to the sound chip that it
    already holds, and each piece of music takes less time to play.
  - The space shooter's star field and scroll lines are updated eight lines
    at a time instead of one.
  - The flame weapon: its segments, its animation and its firing.
  - Sprites: the list of things to draw, the sprite layers, the sprite
    writer, and the players' sprites and the graphics sent for them.
  - Moving objects, keeping track of objects and shots, collisions, and the
    check for whether something is standing on the ground.
  - The status bars, and the reading of the controllers.
  - Some bosses' own code: Pinky Roader, the space shooter's boss and the
    core in the boss rush room.
  - A sound bug (below).


WHAT THE PATCH CHANGES
----------------------

Performance, two players

  The figures below are the share of frames that ran late, with two players
  both holding fire with the flame weapon, which is about the hardest thing
  you can ask of the game. They were measured with test scripts that play
  the same way every time. Each game was played for a minute from the start
  of every part of each stage, bosses included, with the same button
  presses.

                                 Original    Patched
    Stage 1 (jungle)                8.8%       0.1%
    Stage 2 (mine)                  5.8%       under 0.1%
    Stage 3 (airship)               9.1%       0.2%
    Stage 4 (dice palace)           0.9%       under 0.1%
    Stage 5 (Empire's base)         5.3%       0.3%
    Stage 6 (space shooter)        17.4%       0.3%
    Stage 7 (final battle)          6.1%       0.3%
    The whole game                  6.7%       0.18%

  The slowdown comes in patches, so a stage's figure hides how bad its worst
  places were. These are the worst of them, as late frames out of the 3,600
  in a minute:

                                        Original    Patched
    Pinky Roader                            765          5
    The fight at the top of the airship     656         23
    The space shooter's hangars           1,056          2
    The space shooter's boss              1,214        116
    The boss rush                           851          1
    The last boss                           806          6

  The space shooter's boss has the most slowdown left, when both players
  use flame, or flame together with a second weapon. In its blue winged
  form, it's one of the few remaining places where the game couldn't be
  optimized further to get 100% on-time frames, and it still slows down
  briefly there. With other weapons it is at or near full speed: two
  players with chaser lost 774 frames a minute there in the original, and
  lose 7 now.

  The test scripts above hold right and fire, and jump now and then. A second
  kind of script fought each of the game's 27 boss and mid-boss fights the way
  a player would, aiming at the boss and getting out of the way of its
  attacks, with no cheats. With two players each holding two flame weapons,
  the heaviest setup there is, 10.8% of the frames in those fights ran late in
  the original and 0.7% do with the patch. What is left comes in short bursts,
  about a second at a time, when something big blows up.

Performance, one player

  With one player using flame, 0.6% of the original's frames ran late across
  the whole game, and 0.03% do with the patch. The original only slows down
  much in a few places: the waves of enemies in stage 5, and the space
  shooter's boss, where 255 frames a minute were late and 2 are now.

  Because the game now runs at full speed where it used to slow down, busy
  scenes move faster than you may remember, and they're harder for it.

A sound bug

  In the original, a note in the music or a sound effect would now and then
  go flat for a moment when a sampled sound (a voice or an explosion)
  finished playing. Whether it happened depended on timing down to a few
  millionths of a second, so it came and went. The patch fixes it.


WHAT IT DOESN'T CHANGE
----------------------

  - Nothing about how the game plays. Every change was checked by running
    the original and the patched game side by side with the same button
    presses and comparing the game's memory after every frame: 330 runs of
    a minute each, covering every part of every stage and every boss.
  - The graphics, music and sounds are the game's own, apart from a line on
    the title screen with the patch's version.
  - The difficulty settings, the weapons and the two shot types.


THE PATCHED ROM
---------------

  The patched ROM is 1,179,648 bytes, 128 KB bigger than the original. The
  original has almost no free space, and the new code needed room.

  The game checks its whole ROM when it starts, so the patched game takes
  about a fifth of a second longer to show its first screen.


REQUIRED ROM
------------

  Gunstar Heroes (USA).md
  Size:    1,048,576 bytes
  CRC32:   B813CF0D
  SHA-1:   7721E302555F16E3242AD4A47ED87A1DE1882122

  The patch won't apply to any other dump. A .bin with the same contents is
  the same ROM.

  After patching:
  Size:    1,179,648 bytes
  CRC32:   D33AE531
  SHA-1:   B5D9AFA2AFAD267031ABABBAA9281FB229E64659


HOW TO APPLY
------------

  The patch is a BPS file, Gunstar-Heroes-Genesis-Improvement-v1.1.bps.
  Apply it with Flips, or in a browser with Rom Patcher JS
  (https://www.marcrobledo.com/RomPatcher.js/). Both check that you've given
  them the right ROM.

  Keep a copy of your original ROM. The patch is applied to the original, not
  to an already patched copy. That also means it can't be combined with other
  hacks that change the game's code, such as Gunstar Heroes Plus.


EMULATORS AND HARDWARE
----------------------

  The patch has been tested in BlastEm, PicoDrive and Genesis Plus GX. The
  game was played through by hand in BlastEm with one player on version
  1.0, and the space shooter's boss and the boss rush were played by hand
  on 1.1 with two players. It hasn't been tried on a real console or a
  flash cartridge, and it hasn't been tried at 50 Hz (PAL).

  Game Genie codes for the original may not work with the patched game,
  since they change the game's code and some of that code has moved. Codes
  that write to RAM (Pro Action Replay codes starting with FF) work as
  before.


CREDITS
-------

  Patch by Christopher Childress (satelliteoflove).

  Gunstar Heroes was developed by Treasure and published by Sega.

  Thanks to the authors of BlastEm, PicoDrive, Genesis Plus GX, Flips and
  Rom Patcher JS, all of which were a big help in making and testing this.

  The source and notes are at
  https://github.com/satelliteoflove/gunstar-genesis-improvement


VERSION HISTORY
---------------

  1.1 (2026-12-25)  First public release. Nine more
      changes to the game's code, found by profiling boss fights played
      properly: sprites, collisions, the status bars, the flame weapon,
      the sound driver, the ground tests and the boss rush's sphere
      chain. About a quarter as many late frames as 1.0 with two players.
      The patch's version is shown on the title screen.

  1.0  Thirteen changes to the game's code and the sound fix. Not
      released.
