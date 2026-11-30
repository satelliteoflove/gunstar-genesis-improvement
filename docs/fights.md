# Every fight, played properly: the original and the two versions of the patch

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

## Two players, flame and flame

Late video frames, and their share of the video frames not spent on loads.

| Fight | Game time | Original | Version 1.0 | Version 1.1 | Ended |
|---|---|---|---|---|---|
| jungle: Papaya Dance, the mid-boss | 12 s | 17 (2.2%) | 0 (0.0%) | 0 (0.0%) | won |
| jungle: Pinky Roader, the boss | 31 s | 72 (3.7%) | 5 (0.3%) | 1 (0.1%) | won |
| mine: Seven Force, the boss | 64 s | 591 (13.5%) | 59 (1.5%) | 9 (0.2%) | won |
| airship: the fight at the top of the climb | 19 s | 248 (18.0%) | 37 (3.2%) | 8 (0.7%) | won |
| airship: the gunship, a mid-boss | 6 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| airship: the wing, a mid-boss | 15 s | 5 (0.5%) | 2 (0.2%) | 0 (0.0%) | won |
| airship: the helicopter, the boss | 61 s | 931 (20.6%) | 94 (2.5%) | 22 (0.6%) | won |
| dice palace: square 1, the golden snake | 11 s | 43 (6.2%) | 3 (0.5%) | 0 (0.0%) | won |
| dice palace: square 3, the green rocket | 15 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 5, the little robot in the gold room | 18 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 6, the face | 7 s | 20 (4.3%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 7, the tank | 7 s | 1 (0.2%) | 1 (0.2%) | 1 (0.2%) | won |
| dice palace: square 8, the smiling balls | 9 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 11, the green frog | 20 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 14, the cocoon | 13 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 15, the danger room | 42 s | 1 (0.0%) | 1 (0.0%) | 0 (0.0%) | won |
| dice palace: square 18, the boss | 120 s | 45 (0.6%) | 2 (0.0%) | 2 (0.0%) | not over after two minutes |
| Empire's base: the walking machine | 84 s | 119 (2.3%) | 14 (0.3%) | 2 (0.0%) | won |
| Empire's base: the boss | 70 s | 1 (0.0%) | 1 (0.0%) | 1 (0.0%) | won |
| space: Timeron, the mid-boss | 120 s | 43 (0.6%) | 0 (0.0%) | 0 (0.0%) | not over after two minutes |
| space: the shooter's boss | 44 s | 1,357 (34.2%) | 270 (9.4%) | 111 (4.1%) | won |
| space: the boss rush room | 120 s | 3,759 (34.3%) | 851 (10.6%) | 21 (0.3%) | not over after two minutes |
| final battle: the boss at the window | 37 s | 87 (3.8%) | 3 (0.1%) | 1 (0.0%) | won |
| final battle: the boss in the orange room | 50 s | 337 (10.2%) | 158 (5.1%) | 75 (2.5%) | won |
| final battle: the boss on the ledge | 120 s | 166 (2.3%) | 162 (2.2%) | 161 (2.2%) | not over after two minutes |
| final battle: the fight in the blue room | 3 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| final battle: the last boss | 90 s | 915 (14.5%) | 209 (3.7%) | 67 (1.2%) | won |
| **All of them** | | **8,758 (10.8%)** | **1,872 (2.5%)** | **482 (0.7%)** | |

## One player, flame and flame

Late video frames, and their share of the video frames not spent on loads.

| Fight | Game time | Original | Version 1.0 | Version 1.1 | Ended |
|---|---|---|---|---|---|
| jungle: Papaya Dance, the mid-boss | 13 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| jungle: Pinky Roader, the boss | 34 s | 2 (0.1%) | 1 (0.0%) | 0 (0.0%) | won |
| mine: Seven Force, the boss | 67 s | 4 (0.1%) | 0 (0.0%) | 0 (0.0%) | won |
| airship: the fight at the top of the climb | 19 s | 14 (1.2%) | 1 (0.1%) | 0 (0.0%) | won |
| airship: the gunship, a mid-boss | 6 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| airship: the wing, a mid-boss | 19 s | 1 (0.1%) | 0 (0.0%) | 0 (0.0%) | won |
| airship: the helicopter, the boss | 79 s | 13 (0.3%) | 9 (0.2%) | 7 (0.1%) | won |
| dice palace: square 1, the golden snake | 5 s | 54 (14.8%) | 3 (1.0%) | 0 (0.0%) | won |
| dice palace: square 3, the green rocket | 14 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 5, the little robot in the gold room | 13 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 6, the face | 7 s | 29 (6.1%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 7, the tank | 8 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 8, the smiling balls | 11 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 11, the green frog | 120 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | not over after two minutes |
| dice palace: square 14, the cocoon | 13 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 15, the danger room | 25 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| dice palace: square 18, the boss | 120 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | not over after two minutes |
| Empire's base: the walking machine | 101 s | 14 (0.2%) | 1 (0.0%) | 0 (0.0%) | won |
| Empire's base: the boss | 91 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| space: Timeron, the mid-boss | 120 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | not over after two minutes |
| space: the shooter's boss | 58 s | 754 (17.9%) | 67 (1.9%) | 53 (1.5%) | won |
| space: the boss rush room | 120 s | 240 (3.2%) | 14 (0.2%) | 1 (0.0%) | not over after two minutes |
| final battle: the boss at the window | 42 s | 7 (0.3%) | 6 (0.2%) | 6 (0.2%) | won |
| final battle: the boss in the orange room | 51 s | 1 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| final battle: the boss on the ledge | 120 s | 170 (2.3%) | 170 (2.3%) | 170 (2.3%) | not over after two minutes |
| final battle: the fight in the blue room | 3 s | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | won |
| final battle: the last boss | 90 s | 43 (0.8%) | 24 (0.4%) | 22 (0.4%) | won |
| **All of them** | | **1,346 (1.6%)** | **296 (0.4%)** | **259 (0.3%)** | |
