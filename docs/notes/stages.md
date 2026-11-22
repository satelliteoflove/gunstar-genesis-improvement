# Stages, sections, and where the game slows down

Read from the disassembly (`tools/peek.py` for the stage code, which `disasm/gunstar.dis`
mostly doesn't cover) and checked by playing every stage to its end with the harness. The
scripts used along the way are in `scratch/stages/`; the states, contact sheets and raw
survey output are there and in `scratch/states/`. "Probably" marks anything not confirmed.

## 1. Summary

A stage is run by two things: its script, a routine chosen by the stage number that runs
once a frame from `00391C`, and the objects the script and the spawn list release. The script
keeps its place in the word `A950`, which goes up in steps of 4. Most steps wait for the
camera to reach a point, then hold the camera there while a fight goes on, then let it go
when the fight's controller object says the fight is over. There is no general way to start a
stage partway: each stage has exactly one restart point, its checkpoint, chosen by a word per
stage at `A212`, and that's the only place the game itself can start a stage other than its
beginning. `A202`, which earlier notes took to be the section, is the players' vehicle (on
foot, in the mine cart, or in the space shooter's ship).

So the harness gets to the rest by playing there with cheats (vitality refills, killing
enemies by writing their vitality, and on the dice palace's board, choosing the die's
result), and saves the machine at the start of each section, for each emulator core.
`tools/harness/sections.py` lists 66 sections over the seven stages; `Gunstar.start(stage,
section=N)` and `--section N` on `bot.py` and `load.py` start at any of them.

The survey (section 5) played all 66 sections for a minute each, in four ways or (for fights) five. The findings:

- **Two players with flame, holding fire, is what slows the game.** Apart from the slow motion
  below, one player with force is never more than 11 frames late in a second, and averages
  under one late frame a second everywhere. Two players with flame, walking and letting go of
  fire now and then, are at worst 29 late in a second. Two players holding fire run at about
  three-quarters speed or slower over a whole minute in four places.
- **The worst scenes are bosses and the space stage**, not the opening stretches measured
  before: the space shooter's boss (24 late frames a second on average over a minute, about
  60% speed), Pinky Roader (15), the space stage's boss rush room (14), the last boss (13),
  the space shooter's hangars (10). Section 6 has the ten worst and profiles of five.
- **None of them has one cause.** Each spends its time across the usual six or seven systems;
  what changes is which object handler is heavy: a handler that shifts two 512-byte tables a
  word every frame (Pinky Roader), one that writes a scroll value per screen line (the boss
  rush room), and 26 orbiting objects each doing two multiplies (the shooter's boss).
- **Two slowdowns are on purpose.** The boss on the final battle's ledge runs a delay loop of
  about 246,000 cycles in each frame for 84 frames as it falls, a slow-motion effect: 40 late
  frames a second for four seconds, the worst stretch in the game by the numbers but not
  something to remove without asking. And the space stage waits 1.4 seconds in a delay loop
  inside one frame before its boss rush room.

## 2. Routines

| Address | What it does | When |
|---|---|---|
| `01F4DE` | The loading screen (`A284` = `34`). Frame 0 calls `002A12` and copies the random seed `FF0E` to `A20A`; frame 1 calls the stage's setup through `003900`, sets up the players (`00F0E2`) and the camera (`00A6DE`), picks the stage's first-frame delay into `A026` from the table at `01F556`, and switches to the play screen. | Two frames |
| `003900` | Stage setup: jumps through the table at `00390E`, indexed by `A204`, to `003942` (jungle), `0045A6` (mine), `0056AA` (airship), `006B46` (dice palace), `006F66` (Empire's base), `00785C` (space), `00855C` (final battle). | Once per stage start |
| `00391C` | The stage script. Returns at once if bit 7 of `F705` is set (probably while the game is paused; not checked); otherwise jumps through the table at `003934` to `003B38`, `0047FC`, `0058F4`, `006D1C`, `00715C`, `007A3A`, `00872E`. Each of those calls the step routine for `A950` and then code the stage runs every frame (the jungle's is `0042EC`). | Every frame of play |
| `003B40` and the like | The step routine: a jump table indexed by `A950`. The jungle has 23 steps, the final battle 18. | Every frame |
| `004094` | Lets the camera scroll: sets the scroll allowances `A910`/`A930` from the players' positions (`008DEE`), or to a fixed 2 a frame when bit 0 of `A958` is set (the stages that scroll by themselves). | From steps that are waiting for the camera |
| `0041AC` | Holds the camera: clears the scroll allowances. | When a step locks the camera |
| `0041BE` | Sets bit 7 of the players' byte `0E` for each player in play (`A200`); probably makes them face or stand for a scene. Not read further. | From some steps |
| `01EEE8`, `01EF14` | Two routines in the stage select's code that nothing calls (section 7). | Never |
| `040AD8` | The dice palace's board (kind `260`, in `C980`). A state machine on word 4: waits for a throw at state `0C`, moves the token one square at a time, reads the square's kind from the table at `9800`, and starts the room. | Every frame on the board |
| `041FB8` | The die (kind `27C`). When a player grabs and throws it (collision role A1), it bounces, then writes its face and a "thrown" flag to `8044`. | Every frame on the board |
| `041C8A` | Starts the current token (`8046`) moving to the next square. | Per square moved |
| `0461D2` and others | Room handlers (kind `334` and so on). Each first checks that the player in `80D8` threw the die and is in play, and if not goes straight back to the board. | Every frame in a room |

## 3. Data

| Address | Size | Meaning |
|---|---|---|
| `A200` | byte | Players in play: bit 0 player 1, bit 1 player 2. |
| `A202` | word | The players' vehicle, set by every stage's setup: 0 on foot, 4 the mine cart (mine), `0C` the ship (space, before its checkpoint). `00EFF6` picks the player record's kind from it. Not the section. Verified in the code; poking it on the loading screen has no effect, since the setup writes it on the next frame. |
| `A204` | word | Stage times 4. |
| `A206` | word | This stage's checkpoint word, copied from `A212 + A204/2` by the setup, and set to 4 (and copied back) by the script when the checkpoint is passed. Cleared by `0200B6` when a stage is cleared. |
| `A208` | byte | A bit per finished stage of the first four. |
| `A212`-`A21E` | 7 words | The checkpoint word for each stage. 4 starts the stage at its checkpoint. The attract demos set one from a table at `01CCD4` (`01CCAE`): the airship's demo starts at its checkpoint. A new game clears them (a 4 written on the title screen was gone by the stage; where it's cleared wasn't looked for). |
| `A20E` | long | The spawn list's read pointer. Each setup points it at the stage's list, or partway into it when starting at the checkpoint. |
| `A900`, `A904` | longs | Camera x and y, 16.16. |
| `A920`, `A924` | longs | Where the camera is heading (the steps compare these too). |
| `A950` | word | The script's step, in 4s. |
| `A952` | word | A second step counter some stages use for their every-frame code (the dice palace's). |
| `A958` | byte | Bit 7: the camera is held for a fight. Set by the script (25 places), cleared by the fight's controller object when it's over (24 places, all in object handlers). Bit 0: the stage scrolls by itself. |
| `8040`, `8042` | words | Each player's square on the dice board, times 2. |
| `8044` | word | The die's result: bit 15 thrown, low byte the number of squares less one, times 2. |
| `8046` | word | The token being moved: `DE80` player 1's, `DEE0` player 2's. |
| `8048` | word | Squares still to move, counting down by 2. |
| `80D8` | word | The player who threw (`A400` or `A600`). |
| `9800` | 19 words | The board: a word per square, the low five bits its kind (the room), bits 9-12 and 13-15 its place on the screen. The same in every game. |

## 4. How a stage runs, step by step, and its sections

The loading screen sets the stage up on its second frame. The setup reads the stage's
checkpoint word; if it's 0 it loads the stage's graphics, puts the camera at the start, sets
`A950` to 0 and points the spawn list at its start. If it's 4 it does the same for the
checkpoint: a different camera position, `A950` already at the checkpoint's step, the spawn
list partway in, and the players placed there. The Empire's base is the exception: its setup
reads the word and then ignores it (section 7).

From then on the script's steps run the stage. A typical stretch in the jungle:

1. Wait for the camera to reach x = `5B0`, letting it scroll (`004094`) until then.
2. Hold the camera at `5B0` (`0041AC`), set `A958` bit 7, and move on.
3. Wait for `A958` bit 7 to clear. The fight's controller (here a wave controller in `A800`,
   kind `1F8`) clears it when its last enemy is gone.
4. Wait for the camera to reach the next point, and so on.

Some steps last a frame (they set something up and move on), and some stages go back to an
earlier step: the mine's boss is a loop of rooms, and `A950` goes round 4C, 94, 98, 58, 7C,
80, 50, 84, 88, 54, 6C, 70, 50, 74, 78, 58 and so on as the camera moves from room to room
while the boss changes form. The dice palace's script sits at step 18 for the whole board
game, which the board's own controller runs.

The checkpoint is passed by a step that sets `A206` to 4 and copies it to the stage's word
(`003D72` jungle, `004CE2` mine, `005C4A` airship, `006DEE` dice palace, `00734A` Empire's
base, `007D74` space, `008A5A` final battle).

### Getting there

`tools/harness/sections.py` with no arguments lists the sections. Each starts where `A950`
first takes a given value, or, on the dice board, where a given square's room begins. To
reach one, the harness starts the stage (at its checkpoint, by setting the stage's word on the
loading screen, if the section comes after it) and plays with cheats until the section
starts:

- every second, each player's vitality goes back to 100;
- the bot runs right firing, jumping every 24 frames, and lets go of fire now and then (the
  space stage waits for a fresh press of fire after its mid-boss);
- if the script's step hasn't changed for 6 seconds, every object with collision role A5 and
  vitality left gets vitality -1, and anything else with 1,000 or more gets 10 (the final
  boss keeps its vitality in a separate record of kind `010`);
- if the camera hasn't moved for 4 seconds, it tries something else for 6: dropping through
  the floor twice and walking right without jumping (needed in the final battle's pipes,
  where jumping catches the ceiling bar), walking without jumping, going left, or holding up;
- with two players, player 2 is kept on player 1's spot, since a stuck player holds the
  camera and so the other player back;
- on the dice board it throws the die for the player, choosing a result that lands on the
  next square wanted and never on an item square or "the way back" (section 2's `040AD8`).
  The throw has to look like the player's: the result goes in `8044`, player 1's token in
  `8046` and player 1 in `80D8`, or the room starts and ends at once.

The machine is saved as `scratch/states/CORE/STAGE-SECTION-PLAYERS-WEAPONS.state` (for
example `blastem/2-07-2p-flame.state`), one for each core, since a state from one core won't
load on another. `Gunstar.start(stage, section=N)` loads it if it's there, and walks there and
saves it if it isn't. A freshly started core resets the machine on its first frame, so
`Gunstar.load` runs one frame first.

    tools/harness/sections.py                                    # the list
    tools/harness/sections.py 2 --all --core trace --players 2 --weapon flame --sheet scratch/x.png
    tools/harness/bot.py 2 3600 --section 7 --style walk --players 2 --weapon flame
    tools/harness/load.py 2 3600 --section 7 --style walk --hurry 5
    tools/harness/bot.py 2 3600 --core trace --section 7 --prof scratch/prof/x.prof --window 10:30

`--style walk` is the walk's own movement without the cheats, which gets further into a stage
than the other styles. `--hurry S` cuts the vitality of everything with 100 or more by a third
every S seconds, so that a boss goes through its forms within a minute.

States exist for every section on BlastEm and the trace core, for one player with force and
two with flame. Walking from a stage's start to its last section takes from a few seconds
(the trace core) to a few minutes (BlastEm, the dice palace).

The sections, numbered for `--section` as stage-number. "Walked from" is where the walk to
the section begins: the stage's start or its checkpoint. The dice rooms are reached from the
board's own state, with one forced throw each.

| Section | Starts where | Walked from | Video frames of walking to get there (BlastEm, 1 player) | What it is |
|---|---|---|---|---|
| 0-00 | step `00` | start | 0 | jungle: the opening run |
| 0-01 | step `0C` | start | 1611 | jungle: Papaya Dance, the mid-boss |
| 0-02 | step `10` | start | 2168 | jungle: the run to the tree house |
| 0-03 | step `14` | start | 2716 | jungle: the tree house |
| 0-04 | step `1C` | start | 3533 | jungle: the pyramid climb |
| 0-05 | step `30` | checkpoint | 0 | jungle: the checkpoint, over the pyramid |
| 0-06 | step `48` | checkpoint | 3080 | jungle: the forest |
| 0-07 | step `58` | checkpoint | 5028 | jungle: Pinky Roader, the boss |
| 1-00 | step `00` | start | 0 | mine: the opening ride |
| 1-01 | step `18` | start | 514 | mine: the first tunnel |
| 1-02 | step `1C` | start | 2146 | mine: the tunnel with the mine train |
| 1-03 | step `2C` | start | 3746 | mine: the shaft |
| 1-04 | step `40` | start | 6162 | mine: the lower tunnel |
| 1-05 | step `44` | start | 7762 | mine: the long train |
| 1-06 | step `4C` | checkpoint | 0 | mine: Seven Force, the boss |
| 2-00 | step `00` | start | 0 | airship: the climb |
| 2-01 | step `08` | start | 3994 | airship: the fight at the top of the climb |
| 2-02 | step `10` | start | 5082 | airship: the deck |
| 2-03 | step `20` | start | 6747 | airship: the gunship, a mid-boss |
| 2-04 | step `28` | checkpoint | 1 | airship: the checkpoint, on the wing |
| 2-05 | step `2C` | checkpoint | 792 | airship: the wing, a mid-boss |
| 2-06 | step `34` | checkpoint | 1511 | airship: the run to the boss |
| 2-07 | step `38` | checkpoint | 1671 | airship: the helicopter, the boss |
| 3-00 | step `00` | start | 0 | dice palace: the entrance |
| 3-01 | step `08` | start | 1012 | dice palace: the soldier waves |
| 3-02 | step `0C` | start | 5008 | dice palace: the last wave before the board |
| 3-03 | step `18` | checkpoint | 0 | dice palace: the board |
| 3-04 | square 1 | checkpoint | 547 | dice palace: square 1, the golden snake |
| 3-05 | square 3 | checkpoint | 1791 | dice palace: square 3, the green rocket |
| 3-06 | square 4 | checkpoint | 2928 | dice palace: square 4, the timed maze of pipes |
| 3-07 | square 5 | checkpoint | 6930 | dice palace: square 5, the little robot in the gold room |
| 3-08 | square 6 | checkpoint | 8378 | dice palace: square 6, the face |
| 3-09 | square 7 | checkpoint | 9808 | dice palace: square 7, the tank |
| 3-10 | square 8 | checkpoint | 11351 | dice palace: square 8, the smiling balls |
| 3-11 | square 9 | checkpoint | 12598 | dice palace: square 9, the timed maze with soldiers |
| 3-12 | square 11 | checkpoint | 16637 | dice palace: square 11, the green frog |
| 3-13 | square 12 | checkpoint | 18005 | dice palace: square 12, the room of pipes over lava |
| 3-14 | square 13 | checkpoint | 19550 | dice palace: square 13, the mud man, where fire is forbidden |
| 3-15 | square 14 | checkpoint | 30696 | dice palace: square 14, the cocoon |
| 3-16 | square 15 | checkpoint | 32146 | dice palace: square 15, the danger room |
| 3-17 | square 18 | checkpoint | 34456 | dice palace: square 18, the boss |
| 4-00 | step `00` | start | 0 | Empire's base: the opening |
| 4-01 | step `08` | start | 2182 | Empire's base: the first wave |
| 4-02 | step `14` | start | 3566 | Empire's base: the second wave |
| 4-03 | step `20` | start | 5079 | Empire's base: the third wave |
| 4-04 | step `28` | start | 6053 | Empire's base: the run to the checkpoint |
| 4-05 | step `30` | start | 7462 | Empire's base: the walking machine |
| 4-06 | step `34` | start | 9245 | Empire's base: the boss |
| 5-00 | step `00` | start | 0 | space: the shooter opening |
| 5-01 | step `08` | start | 3714 | space: Timeron, the mid-boss |
| 5-02 | step `0C` | start | 4426 | space: the shooter after Timeron |
| 5-03 | step `14` | start | 7655 | space: under the big ship |
| 5-04 | step `1C` | start | 9754 | space: the hangars |
| 5-05 | step `24` | start | 13052 | space: the run to the battleship |
| 5-06 | step `28` | start | 13906 | space: the battleship |
| 5-07 | step `30` | start | 18557 | space: the shooter's boss |
| 5-08 | step `34` | checkpoint | 0 | space: the checkpoint, on foot inside |
| 5-09 | step `3C` | checkpoint | 946 | space: the boss rush room |
| 6-00 | step `00` | start | 0 | final battle: the opening corridor |
| 6-01 | step `08` | start | 1790 | final battle: the pipes |
| 6-02 | step `14` | start | 3572 | final battle: the boss at the window |
| 6-03 | step `1C` | start | 5624 | final battle: the run along the hull |
| 6-04 | step `24` | start | 6994 | final battle: the boss in the orange room |
| 6-05 | step `30` | start | 8338 | final battle: the boss on the ledge |
| 6-06 | step `38` | start | 10304 | final battle: the fight in the blue room |
| 6-07 | step `44` | checkpoint | 0 | final battle: the last boss |

## 5. Where the time goes: the survey

Every section was played for a minute from its saved state, with no cheats but vitality
topped up to 100 every second, in five ways:

- one player with force and two players with flame, each in two styles. "Walk" is
  `--style walk`: right, firing, letting go of fire for 4 frames in 32, jumping every 24
  frames. "Fire held" is `--style right`, the style the earlier measurements used: right with
  fire held all the time, jumping a quarter of the time, each choice held for a second;
- for the boss and fight sections, also two players with flame, walking, with `--hurry 5`, so
  that bosses go through their forms. These numbers come from cheated play: every five
  seconds everything with 100 vitality or more lost a third of it.

Late frames were counted on BlastEm (`bot.play`), from a log of `A280` every video frame, and
work per finished frame on the trace core (`load.measure`, the same buttons). The two cores
don't play exactly the same game once a frame is late on one and not the other, so a late
figure and a work figure in the same row come from similar but not identical play. Seconds
that weren't wholly on the play screen were left out, and so was the first second. So were
seconds holding a long frame, a frame of game that took more than ten video frames: those are
scene changes (section 7), counted in the last column as video frames lost. Frames of game
taking two or three video frames do happen in heavy play and are counted as late frames.

"Late" is the worst second and the average, in video frames late per second (60 would be a
standstill; 30 is every frame of game taking two video frames). "Work" is the worst second and
the average of the work in a finished frame, as a percentage of a frame; over 100 means late
frames. The runs went from the saved states for the sections, which were reached with the
walk's cheats (section 4); the play after the state is uncheated except as said above. The
raw output is in `scratch/stages/survey/` (one JSON file per run), `scratch/stages/survey.tsv`
has every column, and `scratch/stages/table.py` rebuilds it.

| Section | Scene | 1p force, walk: late | 1p force, fire held: late | 2p flame, walk: late | work | 2p flame, fire held: late | work | 2p flame, walk, hurried: late | work | Long frames |
|---|---|---|---|---|---|---|---|---|---|---|
| 0-00 | the opening run | 10 / 0.3 | 1 / 0.0 | 23 / 2.1 | 111 / 73 | 15 / 0.7 | 96 / 78 |  |  |  |
| 0-01 | Papaya Dance, the mid-boss | 0 / 0.0 | 0 / 0.0 | 2 / 0.2 | 84 / 68 | 11 / 2.3 | 100 / 85 | 2 / 0.3 | 81 / 69 |  |
| 0-02 | the run to the tree house | 0 / 0.0 | 0 / 0.0 | 13 / 1.7 | 98 / 76 | 20 / 2.2 | 103 / 82 | 19 / 2.0 | 91 / 76 |  |
| 0-03 | the tree house | 0 / 0.0 | 0 / 0.0 | 12 / 1.1 | 102 / 76 | 24 / 2.7 | 115 / 79 | 12 / 1.1 | 96 / 76 |  |
| 0-04 | the pyramid climb | 1 / 0.1 | 1 / 0.0 | 15 / 1.4 | 107 / 76 | 15 / 3.2 | 105 / 82 |  |  |  |
| 0-05 | the checkpoint, over the pyramid | 0 / 0.0 | 0 / 0.0 | 4 / 0.4 | 97 / 73 | 19 / 4.1 | 109 / 97 |  |  |  |
| 0-06 | the forest | 1 / 0.0 | 0 / 0.0 | 10 / 1.9 | 100 / 78 | 21 / 2.0 | 123 / 86 |  |  |  |
| 0-07 | Pinky Roader, the boss | 0 / 0.0 | 1 / 0.0 | 9 / 3.1 | 96 / 82 | 30 / 15.3 | 118 / 99 | 9 / 1.3 | 96 / 67 | 2 |
| 1-00 | the opening ride | 0 / 0.0 | 0 / 0.0 | 5 / 0.6 | 93 / 74 | 21 / 2.2 | 107 / 82 |  |  |  |
| 1-01 | the first tunnel | 0 / 0.0 | 0 / 0.0 | 5 / 0.4 | 89 / 74 | 24 / 3.2 | 108 / 86 |  |  |  |
| 1-02 | the tunnel with the mine train | 0 / 0.0 | 0 / 0.0 | 6 / 0.4 | 96 / 76 | 24 / 2.6 | 107 / 81 |  |  |  |
| 1-03 | the shaft | 0 / 0.0 | 0 / 0.0 | 1 / 0.1 | 86 / 73 | 2 / 0.2 | 93 / 78 |  |  |  |
| 1-04 | the lower tunnel | 0 / 0.0 | 0 / 0.0 | 7 / 1.3 | 96 / 83 | 16 / 1.8 | 110 / 89 |  |  |  |
| 1-05 | the long train | 0 / 0.0 | 0 / 0.0 | 11 / 2.3 | 96 / 87 | 25 / 8.0 | 112 / 92 |  |  |  |
| 1-06 | Seven Force, the boss | 0 / 0.0 | 0 / 0.0 | 3 / 0.8 | 98 / 84 | 4 / 0.9 | 100 / 75 | 5 / 0.9 | 98 / 84 |  |
| 2-00 | the climb | 0 / 0.0 | 1 / 0.0 | 7 / 1.4 | 99 / 79 | 27 / 6.8 | 135 / 91 |  |  |  |
| 2-01 | the fight at the top of the climb | 1 / 0.0 | 0 / 0.0 | 9 / 1.3 | 96 / 78 | 29 / 8.8 | 116 / 95 |  |  |  |
| 2-02 | the deck | 1 / 0.0 | 0 / 0.0 | 22 / 1.2 | 89 / 71 | 13 / 2.2 | 105 / 87 |  |  |  |
| 2-03 | the gunship, a mid-boss | 0 / 0.0 | 0 / 0.0 | 12 / 0.8 | 104 / 76 | 3 / 0.3 | 92 / 87 | 13 / 1.1 | 108 / 77 |  |
| 2-04 | the checkpoint, on the wing | 2 / 0.0 | 3 / 0.1 | 14 / 1.0 | 100 / 78 | 25 / 3.7 | 115 / 81 |  |  |  |
| 2-05 | the wing, a mid-boss | 0 / 0.0 | 0 / 0.0 | 3 / 0.2 | 100 / 77 | 18 / 2.3 | 103 / 87 | 3 / 0.3 | 100 / 78 |  |
| 2-06 | the run to the boss | 1 / 0.0 | 0 / 0.0 | 11 / 0.6 | 100 / 75 | 30 / 7.3 | 130 / 95 | 11 / 0.5 | 100 / 75 |  |
| 2-07 | the helicopter, the boss | 0 / 0.0 | 0 / 0.0 | 9 / 1.1 | 100 / 80 | 29 / 7.2 | 143 / 94 | 9 / 0.5 | 100 / 76 |  |
| 3-00 | the entrance | 2 / 0.1 | 0 / 0.0 | 17 / 2.3 | 102 / 76 | 3 / 0.1 | 87 / 75 |  |  |  |
| 3-01 | the soldier waves | 1 / 0.0 | 1 / 0.0 | 13 / 2.1 | 96 / 69 | 16 / 0.5 | 111 / 79 |  |  | 63 |
| 3-02 | the last wave before the board | 2 / 0.0 | 0 / 0.0 | 0 / 0.0 | 79 / 57 | 5 / 0.3 | 90 / 80 |  |  | 109 |
| 3-03 | the board | 2 / 0.1 | 0 / 0.0 | 3 / 0.2 | 87 / 62 | 8 / 0.4 | 94 / 89 |  |  | 154 |
| 3-04 | square 1, the golden snake | 1 / 0.0 | 0 / 0.0 | 3 / 0.3 | 84 / 77 | 4 / 0.4 | 94 / 84 | 3 / 0.3 | 88 / 65 | 110 |
| 3-05 | square 3, the green rocket | 1 / 0.1 | 0 / 0.0 | 1 / 0.1 | 83 / 61 | 0 / 0.0 | 67 / 59 | 2 / 0.1 | 87 / 64 | 105 |
| 3-06 | square 4, the timed maze of pipes | 1 / 0.0 | 1 / 0.0 | 1 / 0.0 | 76 / 52 | 1 / 0.1 | 88 / 52 | 1 / 0.0 | 76 / 52 | 65 |
| 3-07 | square 5, the little robot in the gold room | 0 / 0.0 | 0 / 0.0 | 0 / 0.0 | 58 / 42 | 0 / 0.0 | 55 / 49 | 1 / 0.1 | 82 / 54 | 63 |
| 3-08 | square 6, the face | 1 / 0.0 | 0 / 0.0 | 2 / 0.3 | 87 / 72 | 0 / 0.0 | 71 / 66 | 1 / 0.2 | 86 / 71 | 171 |
| 3-09 | square 7, the tank | 1 / 0.1 | 1 / 0.0 | 2 / 0.2 | 85 / 71 | 2 / 0.1 | 91 / 62 | 2 / 0.3 | 85 / 71 | 167 |
| 3-10 | square 8, the smiling balls | 0 / 0.0 | 0 / 0.0 | 1 / 0.1 | 61 / 52 | 0 / 0.0 | 69 / 62 | 2 / 0.2 | 86 / 67 | 107 |
| 3-11 | square 9, the timed maze with soldiers | 1 / 0.0 | 1 / 0.0 | 1 / 0.0 | 75 / 47 | 3 / 0.1 | 90 / 60 | 1 / 0.0 | 75 / 47 | 63 |
| 3-12 | square 11, the green frog | 1 / 0.1 | 1 / 0.0 | 2 / 0.3 | 84 / 52 | 9 / 0.6 | 98 / 54 | 2 / 0.2 | 84 / 61 | 170 |
| 3-13 | square 12, the room of pipes over lava | 0 / 0.0 | 0 / 0.0 | 0 / 0.0 | 75 / 61 | 1 / 0.0 | 83 / 68 | 0 / 0.0 | 75 / 61 |  |
| 3-14 | square 13, the mud man, where fire is forbidden | 0 / 0.0 | 0 / 0.0 | 0 / 0.0 | 51 / 49 | 0 / 0.0 | 50 / 49 | 2 / 0.2 | 84 / 53 | 63 |
| 3-15 | square 14, the cocoon | 0 / 0.0 | 0 / 0.0 | 2 / 0.1 | 66 / 60 | 0 / 0.0 | 71 / 66 | 2 / 0.1 | 83 / 65 | 63 |
| 3-16 | square 15, the danger room | 0 / 0.0 | 0 / 0.0 | 0 / 0.0 | 68 / 57 | 0 / 0.0 | 74 / 66 | 0 / 0.0 | 68 / 54 |  |
| 3-17 | square 18, the boss | 0 / 0.0 | 1 / 0.0 | 11 / 1.1 | 95 / 73 | 30 / 5.4 | 114 / 82 | 11 / 1.1 | 93 / 74 |  |
| 4-00 | the opening | 3 / 0.1 | 11 / 0.8 | 18 / 2.4 | 103 / 78 | 3 / 0.2 | 95 / 80 |  |  |  |
| 4-01 | the first wave | 1 / 0.0 | 7 / 0.2 | 16 / 2.0 | 101 / 71 | 16 / 1.2 | 77 / 72 |  |  |  |
| 4-02 | the second wave | 4 / 0.4 | 0 / 0.0 | 29 / 3.8 | 120 / 74 | 15 / 1.4 | 109 / 78 |  |  |  |
| 4-03 | the third wave | 1 / 0.1 | 2 / 0.1 | 16 / 2.9 | 108 / 80 | 26 / 3.2 | 129 / 90 |  |  |  |
| 4-04 | the run to the checkpoint | 1 / 0.0 | 5 / 0.2 | 25 / 2.4 | 100 / 80 | 30 / 3.6 | 99 / 82 |  |  |  |
| 4-05 | the walking machine | 1 / 0.0 | 2 / 0.0 | 5 / 0.5 | 101 / 69 | 30 / 1.5 | 107 / 83 | 5 / 0.5 | 101 / 69 |  |
| 4-06 | the boss | 0 / 0.0 | 0 / 0.0 | 1 / 0.0 | 70 / 60 | 1 / 0.0 | 82 / 74 | 1 / 0.0 | 80 / 56 |  |
| 5-00 | the shooter opening | 0 / 0.0 | 1 / 0.0 | 15 / 0.9 | 99 / 74 | 30 / 6.6 | 121 / 87 |  |  |  |
| 5-01 | Timeron, the mid-boss | 0 / 0.0 | 0 / 0.0 | 1 / 0.0 | 85 / 75 | 7 / 0.5 | 99 / 89 | 1 / 0.0 | 85 / 75 |  |
| 5-02 | the shooter after Timeron | 0 / 0.0 | 1 / 0.0 | 4 / 0.3 | 90 / 79 | 27 / 7.0 | 114 / 96 | 4 / 0.3 | 89 / 79 |  |
| 5-03 | under the big ship | 0 / 0.0 | 0 / 0.0 | 7 / 0.6 | 93 / 81 | 29 / 8.7 | 114 / 95 |  |  |  |
| 5-04 | the hangars | 0 / 0.0 | 0 / 0.0 | 2 / 0.2 | 90 / 81 | 27 / 9.8 | 119 / 99 |  |  |  |
| 5-05 | the run to the battleship | 0 / 0.0 | 0 / 0.0 | 2 / 0.1 | 93 / 74 | 19 / 2.8 | 110 / 89 | 2 / 0.1 | 93 / 74 |  |
| 5-06 | the battleship | 0 / 0.0 | 0 / 0.0 | 0 / 0.0 | 80 / 73 | 10 / 1.1 | 95 / 87 | 0 / 0.0 | 80 / 73 |  |
| 5-07 | the shooter's boss | 2 / 0.1 | 4 / 0.2 | 10 / 2.6 | 103 / 92 | 30 / 23.8 | 124 / 109 | 14 / 3.2 | 103 / 85 | 128 |
| 5-08 | the checkpoint, on foot inside | 0 / 0.0 | 0 / 0.0 | 11 / 2.9 | 98 / 81 | 16 / 0.7 | 104 / 86 |  |  | 115 |
| 5-09 | the boss rush room | 0 / 0.0 | 1 / 0.0 | 12 / 3.4 | 100 / 84 | 30 / 14.3 | 120 / 99 | 19 / 3.8 | 101 / 83 | 115 |
| 6-00 | the opening corridor | 0 / 0.0 | 0 / 0.0 | 5 / 0.2 | 94 / 70 | 18 / 1.5 | 103 / 85 |  |  |  |
| 6-01 | the pipes | 0 / 0.0 | 0 / 0.0 | 0 / 0.0 | 76 / 62 | 0 / 0.0 | 84 / 76 |  |  |  |
| 6-02 | the boss at the window | 6 / 0.1 | 0 / 0.0 | 4 / 0.2 | 79 / 69 | 3 / 0.2 | 96 / 83 | 12 / 0.4 | 84 / 68 |  |
| 6-03 | the run along the hull | 1 / 0.0 | 1 / 0.0 | 1 / 0.1 | 87 / 64 | 3 / 0.4 | 93 / 78 |  |  |  |
| 6-04 | the boss in the orange room | 0 / 0.0 | 1 / 0.1 | 17 / 1.4 | 103 / 70 | 11 / 1.0 | 118 / 71 | 6 / 0.3 | 106 / 77 |  |
| 6-05 | the boss on the ledge | 0 / 0.0 | 0 / 0.0 | 0 / 0.0 | 64 / 56 | 1 / 0.1 | 78 / 70 | 40 / 2.8 | 271 / 69 |  |
| 6-06 | the fight in the blue room | 1 / 0.0 | 0 / 0.0 | 10 / 1.0 | 92 / 67 | 30 / 7.6 | 122 / 81 | 10 / 1.2 | 100 / 67 | 71 |
| 6-07 | the last boss | 0 / 0.0 | 1 / 0.0 | 7 / 2.2 | 91 / 82 | 30 / 13.3 | 120 / 103 | 21 / 5.1 | 95 / 80 |  |

"Long frames" is the most video frames lost to long frames in any of the runs of that
section. The one-player hurried runs and the BlastEm-only details are in `survey.tsv`.

**Which numbers come from cheated play.** The hurried columns, all of them. The ledge boss's
slow motion (6-05) was seen only in hurried runs, since the unhurried bots didn't beat it in
a minute; the code that causes it runs whenever it's beaten. Every row also starts from a
state reached with the walk's cheats, so the players' score, lives and the like are not what
real play would have there, and in sections after a boss the boss was killed by writing its
vitality. Vitality top-ups to 100 every second apply to every run, as in all the earlier
measurements. Nothing else was poked during the minute measured.

## 6. Where the time goes: the worst scenes, and what could be made faster

### The ten worst

Ranked by the average late frames a second over the minute, in whichever of the five ways
of playing was worst, which for all ten was two players with flame holding fire. Worst and
average late frames a second on BlastEm; work per finished frame on the trace core, worst
second and average.

| Rank | Section | Scene | Late, worst / average | Work, worst / average | Profiled |
|---|---|---|---|---|---|
| 1 | 5-07 | the space shooter's boss | 30 / 23.8 | 124% / 109% | here, `shooterboss_2p_flame` |
| 2 | 0-07 | Pinky Roader, the jungle's boss | 30 / 15.3 | 118% / 99% | here, `pinky_2p_flame` |
| 3 | 5-09 | the space stage's boss rush room | 30 / 14.3 | 120% / 99% | here, `bossrush_2p_flame` |
| 4 | 6-07 | the last boss | 30 / 13.3 | 120% / 103% | here, `lastboss_2p_flame` |
| 5 | 5-04 | the space shooter's hangars | 27 / 9.8 | 119% / 99% | here, `hangars_2p_flame` |
| 6 | 2-01 | the airship: the fight at the top of the climb | 29 / 8.8 | 116% / 95% | no; follows the climb, which was |
| 7 | 5-03 | the space shooter, under the big ship | 29 / 8.7 | 114% / 95% | no |
| 8 | 1-05 | the mine's long train | 25 / 8.0 | 112% / 92% | no |
| 9 | 6-06 | the final battle's blue room fight | 30 / 7.6 | 122% / 81% | no |
| 10 | 2-06 | the airship's run to the boss | 30 / 7.3 | 130% / 95% | no |

Next come the helicopter (2-07, 7.2), the shooter after Timeron (5-02, 7.0), the airship
climb (2-00, 6.8) and the shooter's opening (5-00, 6.6), so the scenes profiled before were
real but not the worst. Walking with flame, the worst was the Empire's base: its second wave
(4-02) reached 29 late frames in a second, and five of its seven sections are among the
nine worst walking, by worst second. Two extra profiles cover that: `base2_2p_flame` and `base4_2p_flame`.

Separately, the boss on the final battle's ledge (6-05) is 40 late frames a second for four
seconds when it's beaten, with one player or two. That's a deliberate delay, below.

### What the profiles show

Each was recorded on the trace core with `bot.py --core trace --style right --players 2
--weapon flame --section N --prof scratch/prof/NAME.prof --window A:B`, which replays the
survey's work run, over the ten worst seconds of that run. Figures are cycles per finished
frame of game; a frame has 127,856. "Whole frame" is the interrupt's total divided by
finished frames, so it includes the sound driver's extra runs on late frames; the sound
driver's own cost is about 13,000 a run in all of them.

| | Shooter's boss | Pinky Roader | Boss rush room | Last boss | Hangars | Base, 2nd wave (walk) |
|---|---|---|---|---|---|---|
| Window (seconds) | 40-50 | 3-13 | 13-23 | 25-35 | 30-40 | 26-34 |
| Finished frames / video frames | 350 / 601 | 474 / 600 | 398 / 600 | 417 / 600 | 418 / 601 | 444 / 480 |
| Whole frame | 150,400 | 122,400 | 144,800 | 139,600 | 136,900 | 103,100 |
| Sprites, `001C32` | 33,100 | 22,500 | 16,300 | 22,800 | 15,800 | 17,300 |
| Objects, `01ABC8` | 26,000 | 26,400 | 29,900 | 18,000 | 10,100 | 16,800 |
| Collisions, `00B188` | 10,100 | 13,000 | 5,500 | 14,300 | 19,600 | 9,200 |
| Players' shots, `018BE6` | 13,200 | 12,400 | 15,600 | 15,700 | 14,600 | 7,100 |
| Players, `00F0E2` | 7,500 | 13,700 | 15,900 | 16,300 | 7,900 | 11,500 |
| Background, `00A37A` | 5,600 | 800 | 10,400 | 10,200 | 15,800 | 6,800 |
| Stage code, `00391C` | 14,100 | small | small | small | 14,100 | 2,100 |

- **The space shooter's boss** (`scratch/prof/shooterboss_2p_flame.prof`). The heaviest by
  far: 118% of a frame. Sprites are 33,100, the most of any scene. Among objects, 26 records
  of kind `028` (handler `027144`) take 15,000 between them: each frame each one works out its
  position on a circle from a sine and cosine table and two `muls`, about 570 cycles apiece.
  They're probably the boss's orbiting pieces or its shots (not checked on screen). The boss
  itself (kind `488`, `04D196`) is 2,800. The stage code is the star field, 14,100, as in
  `docs/notes/shooter.md`. Top routines by own time: `027144` 10.8%, the star loop (`008106`
  in the profile) 9.8%, `001F50` 5.6%, `01ABC8` 5.5%, `00B260` 4.6%.
- **Pinky Roader** (`pinky_2p_flame`). The boss's handler, kind `130` at `0592FC`, is 16,100
  a frame. Most of it is two loops at `05A940` and `05A962` that move two 512-byte tables
  (`9000`-`9200` and `9400`-`9600`) along by one word, every frame, a word at a time: about
  11,000 cycles. The tables are probably a history of the boss's positions that its body
  segments follow; another loop (`05A278`) moves 31 records from `C980` up by the boss's own movement each
  frame. Top by
  own time: `0592FC` 11.4%, `01ABC8` 7.5%, `001EE2` 6.6%, `00B260` 5.9%. Keeping the history
  as a ring with a moving start would remove the copy but would change what's in memory, so
  it couldn't be proved the same by comparing memory.
- **The boss rush room** (`bossrush_2p_flame`). Kind `41C` (`05360A`) is 20,600 a frame. It
  writes a scroll value for each screen line into the scroll table at `FFE400` (loops at
  `0543F0`, `05440A` and `05442A`, about 150 entries a frame), a per-line effect like the
  shooter's star field. Eight records of kind `420` (`055198`), one of the boss rush's
  bosses, add 4,600. The background is
  10,400. Top by own time: `05360A` 5.4%, `001AB8` 4.7% (not looked at), `000D36` 4.0%, `00222C` 3.8%, `01ABC8` 3.4%.
- **The last boss** (`lastboss_2p_flame`). No single heavy thing. The boss's handler
  (kind `5B4`, `05F3B4`) is 5,700, and four records of kind `5D4` (`060910`) 4,550. Players, shots,
  collisions and sprites are each 14,000 to 23,000. Top by own time: `00B260` (collision
  tests) 5.6%, `001EE2` 5.4%, `01ABC8` 4.8%, `001E6E` 3.3%.
- **The hangars** (`hangars_2p_flame`). The star field (14,100), collisions (19,600, the most
  of any scene; `00B260` 8.2% and `00B532` 5.2% by own time) and the background (15,800,
  with `009E0A` 3.9% and the per-line scroll fill `00A434` 2.5%, as described in
  `shooter.md`).
- **The Empire's base, second wave, walking** (`base2_2p_flame`, `--style walk`, seconds
  26-34) and **its run to the checkpoint** (`base4_2p_flame`, seconds 1-4). Ordinary scenes:
  81% and 78% of a frame on average over the window, with bursts. The foot soldiers (kind
  `048`, `02AECE`) are 6.6% in the first. `009E0A`, called from the background's row and
  column rebuild (`00A3B8`), is 4% in both.

### What could be made faster

These are leads from the profiles, not worked out or tried.

- **The general systems.** In every one of the worst scenes, sprites, objects, collisions,
  the players' shots and the players are each 7,000 to 33,000 cycles, as on the airship
  climb. Savings there (`docs/optimization-plan.md`) help all of them. The worst scene is 18%
  over a frame in its worst ten seconds, so the general savings would have to come to about 23,000 cycles
  a frame to clear it, more than for any scene measured before.
- **Pinky Roader's table shift**, `05A940` and `05A962`. It moves 1 KB a word at a time,
  about 11,000 cycles a frame. Moving it a long word at a time, or with `movem`, gives the
  same bytes, as each copy runs away from the overlap (each moves 255 words, so one word
  is left over). Probably about
  half saved (estimated from instruction timings, not measured). Proved the same by comparing
  memory frame for frame from the 0-07 state.
- **The boss rush room's per-line scroll**, kind `41C`. About 150 entries written a frame,
  with a `swap` pair around each. A tighter loop would save a few thousand cycles at most
  (estimated).
- **The shooter's boss's orbiting objects**, kind `028`. Two `muls` each (about 70 cycles
  apiece) for 26 objects is about 3,600 a frame; the rest of their 15,000 is ordinary handler
  work. Not much to gain without changing how they move.
- **The two delay loops** (below) are the largest single costs anywhere, but they're there on
  purpose.

### Deliberate delays

The ROM has six loops of the form "count down a register to zero doing nothing"
(`dbra` to itself). Four are short and in low-level code: `000BD4` in the vertical blank interrupt, run only
when bit 6 of `FF26` is set (probably a debug option), and three at `0017A4` to `00185A`. Two are in stage
code:

- **The ledge boss's slow motion.** When the boss on the final battle's ledge (kind `564`,
  handler `05C94A`) is beaten, it falls, and for each of the 84 frames of the fall its handler
  runs `move.w #$6000,d7` and a `dbra` loop at `05DBCC`: 24,577 turns of 10 cycles, about
  246,000 cycles, nearly two frames. The game runs at about a third of its speed for 4
  seconds (`scratch/prof/ledge_1p_force.prof`, where `05C954` is 71% of all the time). It's
  clearly meant: the delay is a fixed count and only in that state. Seen in the hurried runs;
  the same code runs whenever the boss is beaten.
- **The pause before the boss rush room.** The space stage's step at `007EB2` advances `A950`
  to `3C` and then runs a nested loop of 65 by 16,385 turns, about 10.7 million cycles or 83
  frames, before setting up the room. With the loading after it, that frame of game lasts 115
  video frames, the long frame seen at the start of section 5-09.

Whether to shorten either is a question for Chris, since both change how the game feels; the
second at least happens on a screen with nothing moving.

## 7. Possible bugs and oddities

- **The Empire's base ignores its checkpoint.** Its setup (`006F66`) copies the word `A21A`
  into `A206` and then sets the stage up from the start regardless; every other stage's setup
  branches on the word. Its script still sets the word at `00734A` (step `2C`). Starting the
  base with the word set played exactly as without it, step for step and frame for frame, to
  the end of the stage (`scratch/stages/ex4.log` and `ex4c.log`). So a continue after that
  point probably goes back to the start of the stage; that wasn't tried. In `docs/bugs.md`.
  Sure of what the code does; whether it's deliberate isn't known.
- **Two stage select routines nothing calls.** `01EEE8` sets the chosen stage's checkpoint
  word if a button is down, and `01EF14` adds 16 to the stage number (to reach the three later
  stages). No call, jump or pointer to either was found. They look like leftover debug
  options. Fairly sure they're unreachable; not certain, since a computed jump wasn't ruled
  out. In `docs/bugs.md`.
- **Long frames.** Some scene changes are one frame of game that lasts one to two seconds:
  each dice palace room (40 to 63 video frames, on entering and on leaving), the space stage's
  boss rush room (115), the end of the space shooter's boss (52), the final battle's blue room
  (71). The screen is usually black or fading. The boss rush room's is mostly a deliberate
  delay loop (section 6); the others are probably graphics unpacked inside the frame, which
  wasn't checked. They aren't counted as slowdown here. In `docs/bugs.md`.
- **Two deliberate delay loops**: the ledge boss's slow motion and the pause before the boss
  rush room (section 6). In `docs/bugs.md`.
- **A room only starts for the player who threw the die.** Each room's handler checks `80D8`
  against the players in play and goes straight back to the board otherwise. Not a bug, but
  it's why a cheated throw has to name a thrower.
- **The demo of the airship starts at its checkpoint**, from a table at `01CCD4`. Harmless:
  a new game clears the checkpoint words.
- **Starting vitality goes up by stage**: 100 in the jungle, then 120, 140, 160 and so on to
  220 in the final battle, when a stage is started through the harness. Probably deliberate.
  The harness's bots set it back to 100 every second, so the survey doesn't depend on it.

## 8. Open questions

- **How the survey's bots compare with a person.** Holding fire all the time with two flame
  players is what the worst numbers come from. A person probably lets go more often, and two
  people spread out more than the bots do. The walking style is the other end. Real play is
  probably between them; no recording of real play was available to check.
- **The ten worst ranking depends on the bot.** Holding fire, the bosses and the space stage
  are worst; walking, the Empire's base is. Both lists are in the table.
- **What kind `028` is** in the space shooter's boss fight (26 records, each orbiting), and
  what the Pinky Roader tables at `9000` and `9400` hold. Read from the code, not checked on
  screen.
- **What the long frames in the dice palace and elsewhere are doing.** Probably unpacking
  graphics; not profiled.
- **Where a new game clears the checkpoint words.** `01CCAE` only writes one, for the demos.
  A checkpoint word set on the title screen was gone by the stage, so something clears them,
  but it wasn't found.
- **Whether a continue after the Empire's base's checkpoint goes back to the start.** The
  code says yes; it wasn't played.
- **What `F705` bit 7 is**, which makes the stage script skip a frame. Probably pause.
- **The section numbers' boundaries in the mine's boss and the dice palace.** The mine's boss
  is one section, though the script goes round many steps in it; each dice room is one
  section, from the frame its controller appears.
- **The survey's late figures came from BlastEm and its work figures from the trace core**,
  which play slightly different games once one is late and the other isn't. Where the two
  disagree (a late figure with low work, or the reverse), the BlastEm late figure is the one
  to trust, as `CLAUDE.md` says.
