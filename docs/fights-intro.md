The earlier measurements used bots that hold right and fire and jump now and then. They
don't aim at a boss or get out of the way of what it throws, so they don't put on the screen what a real
fight does. These figures come from a pilot that does both (`tools/harness/pilot.py`).

**How the pilot plays.** Eight times a second it saves the emulator's state, tries each
thing a player could do next (move and aim in any of eight directions or stand still, with
or without a jump; in the space shooter's ship, turn to face any direction) by playing it
ahead for three quarters of a second, and scores what happened: vitality lost counts
heavily against a choice, damage done to the enemy counts for it, and so does ending up in
reach of the enemy and clear of whatever can hurt. Then it puts the state back and plays
the best choice. It writes nothing to the game's memory while it fights, and each fight
starts with the vitality the section's saved state has (100, or 220 at the last boss) and
is never topped up. What comes out is a list of the buttons pressed on each frame of game.

**How the ROMs are compared.** That list is played back on the original, on version 1.0
of the patch (its first thirteen changes, never released) and on version 1.1 (all
twenty-two), each from the same saved state
(`tools/harness/fights.py`). The players' and the objects' memory is compared on every
frame of game, and all three play the same game in every fight below. While the game is
loading graphics in the background the test holds it still, as `same.py` does, so that a
frame of game is the same moment on every ROM.

**What is counted.** A late frame is a video frame in which the game didn't finish a
frame of its own. Video frames in which the game was loading graphics aren't counted
either way: the game waits for those on any ROM. One fight has slow motion of its own:
when the boss on the final stage's ledge is beaten it falls for 84 frames of game with a
delay loop in each (`docs/notes/stages.md`), which is about 170 late frames on every ROM
and is nearly all of that fight's count. Two fights end on a change of scene that is one
frame of game lasting about a second on every ROM (the "long frames" in
`docs/notes/stages.md`): the space shooter's boss (52 video frames) and the last boss
(16). Those are in the counts too.

**Where a fight ends.** A fight is over when the stage's script moves on, when the dice
palace's board comes back, or when the screen changes. No player ran out of vitality in
any of them. Nine weren't over after two minutes of game, where the pilot stops, and
their figures are for the two minutes played:

- The dice palace's boss and the boss on the final stage's ledge were beaten (in about 40
  and 75 seconds) and the pilot then didn't do whatever the stage wanted next.
- The boss rush room is several bosses one after another, and it was still going.
- The green frog's room wasn't cleared with one player (two cleared it in 20 seconds).
- Timeron's vitality isn't kept where the pilot looks, so it fought without knowing
  whether it was doing damage, and the stage didn't move on.

The pilot plays better than a person would in one way: it doesn't make mistakes of
timing, so fights end sooner and with less on the screen than they might. And it is one
way of playing each fight, not an average over many.
