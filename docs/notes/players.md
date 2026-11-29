# The players and their shots

Read from `disasm/gunstar.dis` with the profiles in `scratch/prof/` beside it, and checked
by playing the game with the harness (the scripts are in `scratch/players/`). Cycle figures
name the profile they come from. "Per frame" means per finished game frame. Anything not
checked against the code or a run says "probably".

## 1. Summary

Each player is a `$200`-byte record (`A400`, `A600`) run by `00F0E2` once a frame. A player's
frame reads its input, probes the background around its feet, head and sides, runs one of 43
states (standing, running, jumping, hanging, sliding, grabbing, being hit and so on), and,
in the states that allow it, runs the weapon routine. The weapon routine is chosen from two
weapon slots, so the four weapons give 14 combinations, each with its own small state machine.
Weapons fire by filling records in a pool of 22 `$60`-byte records at `BFC0`-`C7FF` that
`018BE6` walks every frame: eight shot slots per player, plus a slot each for the muzzle
flash and one more each that only hit sparks reach. Shots are ordinary objects. Each frame
a shot animates, takes its owner's sprite priority, checks the background tile under it and
decides whether it can be hit this frame; movement is done for it earlier in the frame by
`01F6F6`, and hits on enemies are found by the collision pass `00B188`, which runs before
the shots and sets a flag they see the same frame. The flame doesn't fly: its six segments each read their position
from a 16-entry trail kept in the owner's record, which the owner advances every frame.
Lightning segments stay attached to the player at a growing distance until the button is
let go. In two-player games each player's shots are drawn and can collide only on
alternate frames.

In the heaviest profile (`ship_2p_flame`) the players take 16,400 cycles a frame and the
shots 15,400, together a quarter of the frame. Nothing in either is extravagant. The time goes
on many small generic helpers (subroutine calls cost about 34 cycles each, and a flame segment
makes six of them), on the flame trail update (about 1,000 cycles per player per frame), and
on the background probes, which go through a wrapper that saves and restores three registers.

## 2. Routines

Cycle figures are from `ship_2p_flame` unless another profile is named; "a call" includes
the routine's children.

### Players

| Address | What it does | How often | Cost |
|---|---|---|---|
| `00F0E2` | For each player record that is in use: input (`00F212`), the record's kind handler through the table at `00054C`, the vitality cap (`00F146`), and removal if bit 4 of byte `02` is set (`00F12E` clears the record but puts the position back). | once | 16,400 a frame (2 players) |
| `00F212` | Input source, by the word at `74`: 0 copies the player's own pad (`00F24C`, `00F272`/`00F286`); the others blank the input or feed scripted presses for stage endings and cutscenes (`00F32C`, `00F39E`, `00F434`, `00F478`, `00F498`, `00F4D2`, `00F404`) and one records or plays back input (`00F29A`, see section 7). While the word at `7A` is nonzero it counts down and the input is blank. | per player | 169 |
| `00F158` | Kind `$008`, the normal player. Calls the routines below in order. Does nothing while `F705` is negative (paused). | per player | 7,870 |
| `00F500` | Weapon switch: a new press of the button in bit 6 cycles byte `72` 1, 2, 3 when both slots hold a weapon, and stops the weapon routine (clears `94` and `96`). | per player | 42 |
| `00F194` | Double-tap detector for left and right (`CE`, `D0`, `D1`), used for the dash and slide. | per player | 164 |
| `01212A` | Background probes, chosen by state through the table at `012138`: on the ground (`012190`), in the air (`01219C`, `0121C6`), hanging (`0121D6`), or none (`01218E`). | per player | 2,380 |
| `0123BC`, `01241A`, `012464` | Floor probes: up to three points 8 pixels apart below the feet; a hit sets bit 1 of `47`, stores the tile class in `82` and snaps Y. | once a frame on the ground | 1,010 |
| `01220C`, `012324` | Wall probes: two points ahead in the direction of motion or facing; a hit sets bit 2 (left) or 3 (right) of `47`, stores the class in `84` and snaps X. | per player | 736 |
| `0124A0` | Ceiling probe at the head; sets bit 0 of `47`, stops upward speed. | per player | about 320 |
| `016BF6` | Applies the pose asked for in `90` (sets `B8`, the animation pointer `08` and the hitbox bytes `28`-`2B`). Called three times a player frame; two calls in three find nothing asked for. | 3 per player | 352 for the three |
| `012BA0` | Keeps the player inside a locked arena (`A01E`-`A024`) when bits 0 and 1 of `86` say so. | per player | 406 |
| `00F5D0` | Turns the floor tile class in `82` into the floor kind in `76` (4 flat, 8 and `C` the two slopes, 0 none). | per player | 144 |
| `00F64E` | The main step: notes a vitality change for the status bar, checks for a fall into a pit (`A01C`), for being crushed (walls on both sides, or floor and ceiling at once), for a hit, for having grabbed or been grabbed, for an item being picked up (`00F86A`), then jumps to the state routine through the table at `00F72C`. | per player | 3,213 (2,462 of it the weapon) |
| `00F72C` table | The 43 state routines, `00F97C` to `011534` (about 8 KB). | one per player | see section 4 |
| `01776A` | The weapon routine, called by the states that allow firing: a recoil timer (`A8`), the weapon dispatch `0177EC`, and when a shot was fired this frame, the firing pose, attack box `2C` by aim direction, and bit 6 of `21`. | per firing player | 2,488 with flame, 1,104 with force (`jungle_1p_force`), 1,629 lightning (`ship_2p_lightning`), 1,254 chaser (`dice_2p_chaser`) |
| `0177EC` | Picks one of the 14 weapon routines from slots `6E` and `70` and the selection `72` (tables `017806` to `0178D8`). | per firing player | small |
| `0179C6`, `017A18`, `017A80` | Aim: the d-pad direction becomes the angle in byte `06` (`012A96`, `012A9A`, `012AD6`); for the flame the current aim `9A` turns toward it by at most `D7` a frame. | per firing player | 300 to 580 |
| `0189F6` | Finds a shot slot for the player: the first free one of its eight, else the first whose byte `03` has bit 6 clear (sparks and dust), which it clears; fails if all eight are real shots. | per shot fired | 2 cycles a frame with flame, 421 a frame with chaser (`dice_2p_chaser`), because a full pool is searched twice every frame |
| `018A70`, `018ACC` | "Is any of my shots still alive?" (used by lightning so a new burst waits for the last one), and "are at least four slots free?" (force plus flame fires four at once). | as needed | small |
| `018B08` | Puts the muzzle flash (kind `$374`) in slot `C320` (player 1) or `C6E0` (player 2), without checking what is there. | per shot fired; every frame with flame | 202 |
| `01852C` | Advances the flame trail: adds the velocity to the position of all 16 entries, moves the head on, and gives the new head a velocity from the aim angle. Only flame (`01845C`) and flame plus flame (`01860E`) call it. | per flaming player | 1,012 |
| `011560` | After the state: adds the carried displacement `B0`/`B4` (platforms) to the position, makes dust (`012A24`), and runs a second per-state routine (table `011576`) that picks the pose and the gun offset `9E`/`A0` from the aim. | per player | 909 |
| `00F61A` | Invulnerability countdown in `7C`, flickering the player by toggling bit 7 of byte `02` with the frame count. | per player | small |
| `00A82A`, `00A86C` | The status bar and join-in logic for player 2 and player 1, by the state in `D4` (tables `00A85C`, `00A89A`: `00A8B6` not playing, `00A9E8` and `00AA5C` the join and weapon-choice menus, `00AB08` playing). They copy the pad into `69`-`6B` only for a player who isn't in play, for the menu. In play they redraw the weapon icons, score and vitality when bits 0, 1, 2 of `81` ask. | once | 1,893 a frame (2 players); 1,517 (`jungle_1p_force`) |

### Shots

| Address | What it does | How often | Cost per call |
|---|---|---|---|
| `018BE6` | Walks the 22 records `BFC0`-`C7A0`: calls each one's kind handler, clears bytes `22` and `47`, adds it to the draw list, and removes it if it asked to be, or if bit 1 of byte `02` is set and it is outside a box around the screen. Nothing while paused. | once | 15,400 a frame; 3,215 of it the walk itself |
| `018C58` | Force shot (kind `$040`). | per shot | 738 (`jungle_1p_force`) |
| `01916C` | Lightning segment (`$158`). | per segment | 911 (`ship_2p_lightning`) |
| `018DB4` | Chaser shot (`$148`). | per shot | 890 (`mine_2p_chaser`), 1,016 (`dice_2p_chaser`) |
| `0196F4` | Flame segment (`$178`). | 11.8 a frame | 972 |
| `018D1E`, `018EAC`, `018F5A`, `0195B0`, `0194A4`, `019206`, `019516`, `01997C`, `019B3E`, `019852` | The combination shots: force+force `$154`, chaser+chaser `$14C`, force+chaser `$150`, force+lightning `$160`, lightning+flame `$15C`, lightning+chaser `$188`, lightning+lightning `$164`, force+flame `$180`, chaser+flame `$184`, flame+flame `$17C`. | not profiled | |
| `01A0E2` | Shot ending (`$18C`): a shot that hits something becomes this (`01A0D8` changes the kind). | | 319 (`dice_2p_chaser`) |
| `018B3A` | Muzzle flash (`$374`), four frames, re-made every frame while flaming. | 2 a frame | 345 |
| `01A246` | Hit spark (`$430`), made by `01A1EA` when a shot's byte `22` has bit 6 set. `01A21C` finds it a slot by searching down from `C320` (or `C6E0`), ten slots. | | |
| `01A132`, `01A15E` | Dust (`$13C`, `$140`) made by the player (`012A24`, `01299A`) in free shot slots. | | |
| `019E16`, `019E56` | Per shot: whether it is drawn and can collide this frame (byte `21` and bit 7 of byte `02`; see section 4). | every shot | 133 |
| `019DFA` | Per shot: copy the owner's sprite priority bit into the shot. | every shot | 72 |
| `00BB74` | The background tile class under a point (shots). | every shot | 158 |
| `0021E8` | The game's general animator, from a table per kind. | every shot | 120 to 190 |
| `019772` | Flame: segment 0 writes the gun position into the newest trail entry; the others read theirs. | per segment | 176 |
| `019DC0` | Lightning: position at distance `48` along the angle (two multiplications). | per segment | 242 |
| `0190E4`, `003202` | Chaser: angle to the target (a division) and a turn of at most `$400`. | per homing shot | 431, of which 270 is `003202` (`mine_2p_chaser`) |

### Shared background lookup

`00B95A` turns a screen point plus the scroll (`A954`, `A956`) into an index into the block
map at `FF0000`, then looks the block's class up in `FF7800`, with flips applied through the
table at `00B9A2`. `00B94A` wraps it, saving and restoring `d0`, `d1`, `a0`. The filters
`00BA4C`, `00BA74`, `00BAA4`, `00BAFC`, `00BB34` call the wrapper and keep only the classes
that count as floor, ceiling bar, ceiling, or wall. `00BC2E` snaps a coordinate to the tile
edge or slope for the class found. `00BB74` is a cheaper copy of `00B95A` without the flips,
used by shots.

## 3. Data

### The player record (`A400`, `A600`)

Fields confirmed from the code unless marked. Bytes are given as bytes, words as words.

| Offset | Meaning |
|---|---|
| `00` (word) | Kind: `$008` the normal player; `$5BC`/`$5C0` the walk off at a stage's end (`00F4EC`). `$3EC`, `$3FC`, `$540` are other player handlers, not identified. |
| `02` (word) | Flags. Byte `02`: bit 7 drawn (toggled for flicker), bits 3 and 2 move by `18`/`1C` in `01F6F6`, bit 4 remove. |
| `04` (word) | State, an offset into the tables at `00F72C`, `012138` and `011576`. |
| `06` (word) | Aim angle asked for (byte `06` is the angle, 0 to 255 round the circle). |
| `08`, `0C` | Animation frame pointer and timing. |
| `0E` (word) | Sprite attribute word. Byte `0E` bit 3 (horizontal flip) is facing left; bit 4 (vertical flip) is hanging upside down; bit 7 (word bit 15) priority, which shots copy. |
| `10`, `14` (long) | X and Y, 16.16. |
| `18`, `1C` (long) | X and Y speed. `01F862` clamps X speed to `A978`. |
| `20` | Sprite layer (shots go 4 layers in front, the muzzle flash 8). |
| `21` | Collision lists the player is in: `$8A` normally (bits 7, 3, 1). Bit 1 means "can be grabbed". Bit 0 is set for one frame by `012922` when fire is newly pressed with a direction held, which is a grab attempt. Bit 6 is set on frames when a shot was fired (`01778E`). |
| `22` | Collision results from `00B188`: bit 7 hit, bit 0 grabbed something, bit 1 was grabbed. |
| `23` | Bit 7 player 1, bit 6 player 2 (shots copy these two bits). Bit 4 knocked down (probably; set by crushes, by vitality running out, and when `7E` runs out). Bit 3 touching an item. Bit 2 invulnerable (can't be grabbed). Bit 1 being held. |
| `24` (word) | Vitality, capped at 999 every frame by `00F146`. |
| `26` (word) | Probably attack power; set to 4 on frames when the player fires. Shots get theirs from small tables indexed by `A20A`, probably the difficulty. |
| `28`-`2B` | Hitbox: top, bottom, left, right offsets (signed bytes), from the pose. `2C`-`2F` a second box, probably the attack box (set from the aim when firing, and to a fixed box by the grab attempt). `30`-`36` the box in screen coordinates, worked out by `00B260`. |
| `40` (word) | The record this player grabbed. `42`: the record that touched or grabbed this player, or the item being touched. `AE`: the record being held. |
| `47` | Background contact this frame: bit 0 ceiling, 1 floor, 2 wall on the left, 3 wall on the right. Cleared by `01F862` each frame. |
| `69`, `6A`, `6B` | Buttons held, newly pressed, released. Bits 0-3 up, down, left, right; bit 4 fire; bit 5 jump; bit 6 weapon switch; bit 7 probably start (which button is which comes from the options). |
| `6E`, `70` (words) | The two weapon slots: 0 empty, 4 force, 8 lightning, `C` chaser, `10` flame. |
| `72` | Which slots are in use: 1 the first, 2 the second, 3 both (the combination). With one weapon it is 3 and the second slot is empty. |
| `74` (word) | Input source (see `00F212`). `7A`: frames of blank input. |
| `76` (word) | Floor kind from `00F5D0`. |
| `7C` (word) | Invulnerability frames left. |
| `7E` (word) | Probably hits left before a knockdown; set to 4 to 7 at random by `012B8E`. Not fully checked. |
| `80` | Bit 7 keeps track of a 9-pixel sprite offset that changes with facing (`016C44`). |
| `81` | Status bar redraw requests: bit 0 weapon icons, 1 score, 2 vitality. |
| `82`, `84` (words) | Tile class under the feet and at the wall, from the probes; cleared each frame by `01F862`. `82` = 0 means in the air. |
| `86` | Mode bits. Bit 1 keeps the player between the arena's left and right edges, bit 0 between its top and bottom; bit 7 changes poses and makes dust (not identified). |
| `90` (word) | Pose asked for, applied by `016BF6`; `B8` the current one. |
| `94` (word) | The weapon routine's state (0 start, 4 delay, 8 and `C` firing, `10` let go). |
| `96` | Weapon flags: bit 7 delay running, bit 5 beam or flame active (segments stay attached while it is set), bit 4 aim moved, bit 3 a shot was fired this frame, bits 6, 2, 1 aim modes. |
| `98` (word) | Weapon counter: fire delay, or how many segments made so far. `9C` the delay to reload it with. |
| `9A` (word) | Current aim. `9E`, `A0`: the gun's offset from the player's position. |
| `A2` (word) | Chaser target (a record address), and spacing of the segment being made. |
| `A4` (word) | Flame trail head, 0 to `$78` in steps of 8. |
| `A8` (word) | Recoil timer (8 frames after each shot). |
| `B0`, `B4` (long) | Displacement to add once (from platforms), cleared after use. |
| `BA` | Flame sound timer. `BC`, `BE`: status bar icon state and the vitality last shown. |
| `C2` (long), `C6` | Input recorder pointer and run length (see section 7). |
| `CA` (word) | Which character (0 or 4); chooses the pose tables and status bar art. |
| `CE`, `D0`, `D1` | Double-tap detector. |
| `D4`, `D6` | Status bar state and its step. |
| `DC`, `E0` up | The animation frame last sent to video memory, and the DMA commands for the player's tiles. |
| `100`-`17F` | The flame trail: 16 entries of 8 bytes (X speed, X × 16, Y speed, Y × 16), a ring with its head in `A4`. Other combinations (`0188FA`, `0192C2`, `019C04`, `019D28`) use this area in their own ways. |

### The shot pool (`BFC0`-`C7FF`)

22 records of `$60` bytes, walked by `018BE6` in address order.

| Records | Used for |
|---|---|
| `BFC0`-`C260` (8) | Player 1's shots, from `0189F6`; also dust (first free only) and hit sparks. |
| `C2C0` | Reached only by player 1's hit sparks (and dust searches stop just before it). |
| `C320` | Player 1's muzzle flash; hit sparks try it first. |
| `C380`-`C620` (8) | Player 2's shots. |
| `C680`, `C6E0` | The same as `C2C0` and `C320`, for player 2. |
| `C740`, `C7A0` | Nothing found that uses them, and they were empty in every run looked at. Probably unused. |

A shot record uses the common object fields (`00`, `02`, `04`, `08`-`0E`, `10`-`1C`, `20`-`23`,
`2C` box) and these of its own: `4A` segment number, `4C` owner record, `4E` chaser target,
`48` lightning distance or muzzle flash timer, `50` flame segment's distance back along the
trail. Byte `02` (`$8C` for flying shots) says it is drawn, moved by its speed, and removed
off screen; flame segments use `$80` (drawn only). Byte `03` bit 6 set means "a real shot, not
to be taken by `0189F6`". Removing a record (`01ADB0`) clears all 96 bytes, so a free record
is all zeros.

## 4. A frame, step by step

The order inside `01F566` matters for the players. `01F6F6` runs first and moves the two
players, `A800` and everything on the previous frame's draw list (the shots among them) by
their speeds. `00B188` then builds the collision lists from byte `21` of the same records
and tests them. It sets bits 0 and 1 of `22` for grabs (read at `00B60E`), and probably bit 7
on a hit player and bit 6 on a shot that hit something (those tests weren't read). Then `00F0E2` runs the players, `018BE6` the shots, `01ABC8`
everything else, and `00A82A` the status bars. Since collisions are tested before the
players and shots run, both see this frame's collisions, and what they write into byte `21`
is used next frame.

### A player

1. Input. `00F212` copies the pad into `69`-`6B` (or blanks it, or plays a script).
2. `00F500`: the weapon switch button cycles `72`.
3. `00F194`: double taps.
4. `01212A`: probes for the state's class. On the ground that is two wall probes, up to three
   floor probes and a ceiling probe, about six lookups (`ship_2p_flame` averaged five).
5. `016BF6`, `012BA0` (arena edges), `00F5D0` (floor kind).
6. `00F64E` checks pits, crushing, hits (`00F782` decides between a small hit and a
   knockdown), grabs and items, then runs the state.
7. The state routine reads the buttons and the probe results and either stays or jumps to
   another state's set-up code. States that allow firing call `01776A`, and many also call
   `012922` for the grab attempt.
8. `011560` applies carried movement, dust and the pose and gun offset for the aim.
9. `00F61A`: invulnerability flicker.

### States

The state is the word at `04`. Most states have a set-up entry just before the code in the
table that sets `04`, `21`, the pose and the speeds. Names below come from watching the state
change under set inputs (`scratch/players/probe2.py`, `probe6.py`, `probe7.py`) and from which
probe class the state uses; unlisted ones were not seen.

| State | Routine | Probes | What it is |
|---|---|---|---|
| `04` | `00F9AC` | ground | Standing |
| `08` | `00FABC` | ground | Standing and firing |
| `0C` | `00FD0A` | ground | Crouching |
| `10` | `00FDCC` | ground | Crouching and firing |
| `14` | `00FFD2` | ground | Running |
| `18` | `0104D6` | air | Jumping |
| `1C`, `28` | `0105E0` | air | Falling (after a jump; off a ledge) |
| `20` | `0106F2` | air | Jumping while firing |
| `24` | `01078C` | air | Falling while firing |
| `38` | `010B08` | ground | Sliding |
| `3C`, `40`, `44` | `010BE2`, `010C92`, `010D4A` | hanging | Probably hanging under a platform (`3C` seen after `48`; the other two not seen) |
| `48` | `010DFE` | ground | Probably dropping from a platform to hang under it (down and jump on a platform) |
| `4C` | `0112AC` | ground | Grabbing on the ground |
| `50` | `011350` | none | Grabbing in the air |
| `54` | `0113C2` | none | Grabbed by an enemy (probably) |
| `58` | `0114CC` | air | Being thrown (seen on the thrown player) |
| `60` | `0100FA` | ground | Running and firing |
| `70` | `00F94E` | none | Out of play (position and speed cleared) |
| `80` | `00FC0E` | ground | Turning round |
| `88`, `94`, `98` | `01106C`, `01110C`, `0110B2` | air, ground, ground | Climbing up onto a platform from below, in three steps (probably) |
| `A8` | `011440` | none | Held by the other player |
| `00` | `00F97C` | none | First frame (sets up and becomes `04`) |

Hits, knockdowns and death run through `010E20`, `010E74`, `010F0A`, `010FA0`, `011000` and
`011192` (the pit); which state numbers they use wasn't sorted out.

### Weapons

`0177EC` reads `72`. With bit 0 set it dispatches on the first slot (`017806`), and that
routine checks bit 1 and the second slot (`017860`, `017888`, `0178B0`, `0178D8`). With only
bit 1 set it dispatches on the second slot alone (`01782E`). Every pair leads to the same
routine whichever order it is in, so there are four single weapons and ten pairs:

| Weapon | Routine | Shot kind | Fires |
|---|---|---|---|
| Force | `0178EC` | `$040` `018C58` | one shot every 3 frames |
| Lightning | `017ED0` | `$158` `01916C` | a burst of 8 segments, one a frame, then waits until none is left |
| Chaser | `017BFC` | `$148` `018DB4` | one every 3 frames |
| Flame | `0183C4` | `$178` `0196F4` | 6 segments that stay while the button is held |
| Force + force | `017B22` | `$154` | every 2 frames |
| Force + lightning | `0182EA` | `$160` | |
| Force + chaser | `017DB0` | `$150` | every 2 frames |
| Force + flame | `0186C6` | `$180` | four at once every 13 frames, if four slots are free |
| Lightning + lightning | `018204` | `$164` | every 2 frames |
| Lightning + chaser | `017FC2` | `$188` | |
| Lightning + flame | `0180F8` | `$15C` | every 2 frames |
| Chaser + chaser | `017CD6` | `$14C` | every 3 frames |
| Chaser + flame | `018858` | `$184` | 8 segments |
| Flame + flame | `018576` | `$17C` | 8 segments |

Each weapon routine is a small state machine on `94` (its own jump table of four or five
entries). The pattern is the same throughout: a delay of `9C` frames after the button goes
down (with bit 7 of `96` set meanwhile), then firing while the button is held,
then a delay after it is let go before the player leaves the firing pose. Firing calls
`0189F6` for a slot, writes the kind, the sprite layer and the owner bits of `23` into it,
plays a sound, and calls `018B08` for the muzzle flash. The new shot runs its set-up the same
frame, since `018BE6` runs after the players.

### A shot

`018BE6` calls the handler. A handler's first frame (state 0) sets the flags, box and speed
from the owner's aim (`019142`: sine table at `0297FC`, shifted up by a power of two) and its
position from the owner's position plus the gun offset (`019DA6`). Every frame after that
(and the first frame too, by falling through), the force shot, for example:

1. `019E16`: in a one-player game, sets byte `21` to `$40` (in the "shots" collision list) and
   bit 7 of byte `02` (drawn). In a two-player game (`A200` = 3) it does that only on
   alternate frames, player 1's shots when bit 0 of `A001` is set and player 2's when it is
   clear, and otherwise clears both. So in two-player games each player's shots flicker at 30
   Hz and are tested against enemies half as often.
2. `0021E8` with the kind's animation table.
3. `019DFA`: copy the owner's priority bit.
4. Off screen (outside a box of 320 by 224 from `80`,`80`) it asks to be removed.
5. If the collision pass marked it hit (bit 6 of `22`) it becomes the ending `$18C`.
6. `00BB74` at its position; a solid tile also ends it.

The others differ in step 2 to 6:

- **Lightning** segments stay attached while the owner's bit 5 of `96` is set: each frame the
  segment takes the owner's aim, picks a sprite for it (`019616`), and places itself at
  distance `48` along the aim from the gun (`019DC0`, two `muls`), then adds `$40` to `48`. So
  the burst moves outward 16 pixels a frame as a line of segments that turn with the aim.
  When the button is let go they fly straight with a speed from the aim (state 8). They have no
  background test, and are removed by the generic off-screen test in `018BE6`.
- **Chaser** shots take a target when made (`0190AE`: the next record after the player's last
  target in the list at `B980`, probably the things that can be hit, counted by `F738`, round robin). While the
  target is still hittable (bit 5 of its `21`) the shot turns toward it each frame by at most
  `$400` (`0190E4`, which calls `003202`, an arctangent with a `divu`), and works out its
  speed and sprite again (`019142`, `019030`). Once the target is gone it flies straight.
- **Flame** segments don't move by speed at all. The owner's `01852C` adds each trail entry's
  speed to its position every frame and starts a new entry at the head, aimed along `9A`.
  Segment 0 puts the gun position into the head entry (`019772`), and segment n reads the
  entry its spacing back (`50`, from the table at `01851C`: 0, 1, 2, 4, 6, 8 entries for the
  six flame segments, and 10 and 12 more for flame + flame). So the flame is a stream of
  points each launched from the gun one frame apart, which bends as the player moves and
  aims. A segment over a solid tile zeroes the speed of its trail entry, so the flame piles
  up against walls. Segments are removed together when the button is let go (bit 5 of `96`
  clears); flame + flame segments instead fly off with their entry's speed. Segment n is made
  only once the head has gone past its spacing, one a frame, so a flame grows to full length
  over 9 frames.

### What the second player changes

Everything per player is done twice: `00F158`, the weapon, and up to 10 shot records, so
players and shots roughly double. The pool walk is the same 22 records either way. The status
bar code runs for both players in either mode (in a one-player game the second one sits in
its "press start" state). The one saving is the alternate-frame collision and drawing of shots
in `019E16`, which keeps the collision pass and the sprite builder from doubling too.

## 5. Where the time goes

### Players

Per player per frame:

| | `ship_2p_flame` | `jungle_1p_force` |
|---|---|---|
| `00F158` in all | 7,870 | 6,221 |
| Background probes `01212A` | 2,380 | 2,219 |
| Weapon `01776A` | 2,462 | 1,040 (it runs on 94% of frames) |
| The rest of `00F64E` (checks and the state routine) | 750 | 750 |
| `011560` | 909 | 905 |
| `012BA0` | 406 | 359 |
| `016BF6`, three calls | 352 | 346 |
| `00F194`, `00F5D0`, `00F500` | 350 | 340 |
| Input `00F212` and the vitality cap | 211 | |

So the players' own 8,000 cycles each are a quarter background probes, a quarter (with flame)
the weapon, and the rest spread over a dozen small jobs of 150 to 900 cycles. Of the
probes, a lookup costs about 320 cycles: the filter (about 40), the wrapper `00B94A` (106 of
pure overhead: a `movem.l` of three registers each way, `jsr`, `nop`, `rts`), and `00B95A`
itself (175). `ship_2p_flame` made 10 lookups a frame for the two players, 1,060 cycles
of it wrapper overhead. `jungle_1p_force`, with one player walking over more varied ground, made 12.2 lookups a frame.

With flame, 1,012 of the weapon's 2,488 cycles a call are the trail update `01852C`. Its loop
does 16 entries at 50 cycles each (`move.w (a1)+,d1` 8, `add.w d1,(a1)+` 12, twice, and `dbra`
10). Aiming (`017A18`) is 580, the muzzle flash 202, the flame sound timer 77, and the two
levels of jump tables about 190.

### Shots

`018BE6` per frame and per shot handler:

| Profile | Shots a frame | Cycles a shot | `018BE6` a frame |
|---|---|---|---|
| `jungle_1p_force` | 1.8 force | 738 | 3,732 |
| `ship_2p_lightning` | 3.6 lightning | 911 | 6,436 |
| `mine_2p_chaser` | 12.3 chaser | 890 | 15,004 |
| `dice_2p_chaser` | 8.7 chaser | 1,016 | 13,791 |
| `ship_2p_flame` | 11.8 flame | 972 | 15,408 |
| `jungle_2p_flame` | 11.7 flame | 972 | 15,263 |

On top of the handler, each record in use costs about 200 cycles in the walk (dispatch, two
`clr.b`, the draw list, the flag tests) and each empty one 44. In `ship_2p_flame` there were
13.8 records in use a frame and 8.2 empty: 3,215 cycles for the walk.

### Why a flame segment costs about 1,000 cycles

The 972 cycles of a call to `0196F4` in `ship_2p_flame`:

| | Cycles |
|---|---|
| Animation (`0197CE` picks a table by segment number, then `0021E8`) | 190 |
| Position from the trail (`019772`) | 176 |
| Background test (`00BB74`) | 158 |
| Draw and collide flag (`019E16`) | 133 |
| Priority bit (`019DFA`) | 72 |
| Hit spark check (`01A1EA`) | 44 |
| Its own instructions, including six calls at 18 cycles each | 199 |

There is no multiplication or division in it. It is the sum of generic helpers, each paying
for its own call and return (18 + 16 cycles) and three of them loading the owner pointer
from `4C` again. With the walk's 200 a segment costs about 1,170, and 12 segments are on screen
with two flaming players: 14,000 cycles. The owners add another 1,012 each for the trail.

### Chaser

With chasers, about 4 shots a frame are homing at any time (`mine_2p_chaser`), at 431 cycles
each for `0190E4` (270 in the arctangent, whose `divu` takes about 140). The full pool also
makes `0189F6` search all eight slots twice every frame the button is held and fail: 540
cycles a call on average, 421 a frame in `dice_2p_chaser`.

## 6. What could be made faster

All the savings are worked out from 68000 timings and the execution counts in the profiles.
`ship_2p_flame` finishes 676 game frames in its stretch. None of these was tried.

The general way to show a change is safe is the same for all of them: play the original and
the changed ROM side by side in the harness with the same inputs (the bot with a fixed seed is
enough), and compare every frame the player records (`A400`-`A7FF`), the shot pool
(`BFC0`-`C7FF`), the object pool, the draw list (`ED00` up), the random seed (`FF08`), the
frame counter `A000` and the sprite table copy at `E000`. Each run should cover two players
with each weapon and some combinations, stage ends, deaths and grabs. Where a change leaves
some bytes different on purpose, the comparison has to leave out exactly those.

### 6.1 Flame trail: update only the entries that will be read

**Where:** `01852C`.

**What:** Of the 16 entries, the flame's segments read only the head and the 8 entries
behind it (spacings 0 to 8), and flame + flame the head and 12 behind. The update runs before
the head moves, so only the 8 (or 12) entries behind the current head need their position
advancing; the oldest entries are never read again before they become the head, and then
their speed is set by `01852C` and their position by segment 0. Unrolling the loop over just
those entries, with a computed entry point and one split where the ring wraps, does the job.

**Saving:** now 16 × 50 + 4 = 804 cycles for the loop. Unrolled over 8 entries at 40 (8 + 12 +
8 + 12) is 320, plus about 80 for working out where to start and the wrap: about 400. So about
400 cycles a call; with 1.98 calls a frame in `ship_2p_flame`, about 800 a frame. For flame +
flame, 12 entries: about 240 a call.

A smaller, exactly equivalent version just unrolls all 16: 16 × 40 = 640, saving 164 a call,
about 325 a frame.

**What could go wrong:** the claim that nothing reads the older entries rests on the spacing
table, `0196F4`, `019852` and the order of the frame. Other weapons use `100`-`17F` in their own
formats, and the trail isn't cleared when firing starts (only `A4` is), so a weapon that read
entries it hadn't written would see different values. Every path that changes weapon found
(`00F500`, `00F86A`) stops the weapon first, which restarts the trail. A segment is made only
once the head has gone past its spacing, so segments read only entries written since the
restart. If the count were wrong for flame + flame its last segments would drift.

**Proof:** the comparison above, leaving out the trail entries further back than 8 (flame) or
12 (flame + flame) from the head. The segments' positions (`10`, `14` of each shot) come from
the trail, so if they match every frame the trail entries that matter match. The unroll-all
version needs no exception.

### 6.2 Write the flame segment's per-frame code straight through

**Where:** `0196F4`, and the same idea for `018C58`, `018DB4`, `01916C` and the combination shots.

**What:** put the bodies of `01A1EA` (just its first test), `019E16`, `019DFA`, `019772` and
`00BB74` into the handler instead of calling them, call `0021E8` directly instead of through
`0197CE`'s `jmp`, and keep the owner's record in a spare address register (`a2`; `0021E8` uses
only `d0`, `d1`, `a0`) so it is loaded once instead of three times. The order of the steps must
stay as it is: `019DFA` must come after the animator, which rewrites byte `0E`.

**Saving per segment:** 34 for `01A1EA` (call and return), 34 for `019E16`, 10 for the
animation (`jsr` 20 instead of `bsr` 18 plus `jmp` 12), 46 each for `019DFA` and `019772`
(call, return and the reload of the owner), 36 for `00BB74`: about 206. At 11.8 segments a
frame that is about 2,400 cycles a frame in `ship_2p_flame`. The force shot would save about
104 a shot (four helpers), and the homing chaser about 200 (six). In `mine_2p_chaser`, with
12.3 shots a frame and two to six helper calls each, probably 1,500 to 2,000 a frame.

**What could go wrong:** the handlers grow and must move to free ROM space, with the kind table
at `00054C` pointing at the new copies; the helpers stay for everything else. Any code that
jumps into the middle of a handler (the shared exits `018CE2` and `01A0D8` are reached by
branches from many handlers) has to keep working. Condition codes after the inlined background
test must be the same as after the `rts`.

**Proof:** the general comparison, with no exceptions; nothing in RAM should change.

### 6.3 Work out the flicker phase once a frame

**Where:** `019E16` and `019E56`, called by every shot every frame.

**What:** the result depends only on whether two players are in (`A200` = 3), the shot's owner
bit and bit 0 of `A001`, so it is the same for every shot of a player in a frame. `018BE6`
could work out the value of byte `21` for each player's shots once, before the walk, and each
shot would then only test its owner bit and copy that value (and set or clear bit 7 of `02`
to match).

**Saving:** the routine's body is about 134 cycles on the two-player path (two absolute-address
tests at 16, the owner test at 16, three branches at 10 to 12, the two writes at 16 and 20,
the `rts` at 16; the profile measured 133), so about 118 once inlined as in 6.2. With the value
ready: the owner test 16, a branch 10, a load and a store 24, the branch on it 10, the bit
write 20: about 80. That is about 40 a shot on top of 6.2, about 480 a frame in `ship_2p_flame`.

**What could go wrong:** it needs two free bytes of RAM, which haven't been looked for. It must
be computed after `A001` stops changing for the frame (it changes only at `01F634`, after the
shots). `019E56` uses `$C0` instead of `$40`.

**Proof:** the general comparison, leaving out the two new bytes.

### 6.4 The background lookup wrapper

Done, with the filters folded in: change 21 in `docs/optimizations.md` (`patch/ground.s`).

**Where:** `00B94A` (and its 21 callers indirectly).

**What:** `00B94A` saves `d0`, `d1`, `a0` with `movem.l` (32 cycles), calls `00B95A` (`jsr` 18,
then a `nop` 4), restores them (36) and returns. A copy of `00B95A`'s body inside `00B94A`
removes the `jsr`, `nop` and `rts` (38 cycles). Going further, the body can be written to work
in `d2`, `d3` and `a1`, leaving `d0`, `d1`, `a0` alone, so that only `d3` and `a1` need saving
(24 and 28 cycles with `movem.l`, which also leaves the flags alone for the caller's
`beq`). That saves 16 more, less about 12 for the extra instructions the body then needs
(clearing the top of `d2` after the class lookup, one more register copy). Together, about 42
cycles a lookup.

**Saving:** 10 lookups a frame in `ship_2p_flame`: 380 a frame for the first step, about 420 with
the second. 12.2 a frame in `jungle_1p_force`: 460 to 510.

**What could go wrong:** callers test the Z flag on return, so the last instruction that sets
flags must still be the load of the result, and nothing after it may change them. `00B95A` is
also called directly by about 18 enemy routines, which are left alone. Folding the filters
(`00BA4C` and the others) into copies of the body as well would save another 34 a lookup, at the
cost of five copies.

**Proof:** the general comparison, with no exceptions.

### 6.5 Smaller ones

- **Skip `016BF6` when there's no pose to apply.** Two of three calls return at once; testing
  `90` before the `jsr` (22 cycles instead of 58) saves 36 a call, about 145 a frame in
  `ship_2p_flame`. Exactly equivalent.
- **One search in `0189F6`.** When the pool is full it searches all eight slots for a free one
  (44 cycles each) and then all eight again for one with bit 6 of byte `03` clear (52 each),
  then fails, every frame the button is held. One pass that notes the first stealable slot while
  looking for a free one gives the same answer for about 70 a slot, about 560 instead of 770 on
  a failure. `dice_2p_chaser` made 0.78 calls a frame, so up to about 160 a frame. Exactly
  equivalent.
- **Stop the walk at `C740`.** If `C740` and `C7A0` are really never used, ending `018BE6`'s
  loop at `C740` saves 88 a frame. Needs a search of the whole game for anything that writes
  there (the ROM scan found none) and a long comparison run.
- **Keep the weapon routine's address.** `0177EC` goes through two jump tables every frame
  (about 190 cycles a firing player) for a choice that changes only on a weapon switch or an
  item. Keeping the address in the player record would save about 120 a player, but changes
  the record's contents and needs a free word in it. Probably not worth it.
- **Floor probes on one column.** `0123BC` looks up to three points in the same column 8 pixels
  apart, each through the full lookup. Working out the column part once and stepping the row
  by `$80` in the map would save about 30 cycles and the wrapper overhead on the second and
  third points. With 6.4 done, probably about 100 a frame for two players.

Altogether, in `ship_2p_flame`, 6.1 to 6.5 come to about 4,300 cycles a frame (2,400 + 800 +
480 + 420 + 145 + 88), 3.4% of a frame, against heavy stretches that are 5% to 13% over.

## 7. Possible bugs and oddities

### A grab from a firing jump stops the player in mid-air

**Where:** `00F830` and `01124A`. When a grab lands, `00F830` sends the player to the air grab
(`0112EE`, state `50`) only if the state is `18`, `1C` or `28`, and otherwise to the ground grab
(`01124A`, state `4C`). But the grab attempt `012922` is also called from states `20` (jumping
while firing, at `010732`) and `24` (falling while firing, at `0107DA`). A grab made in those
states goes to the ground grab, which zeroes the player's speed; the next frame state `4C` finds
no floor and drops into falling.

**What happens:** checked with two players (`scratch/players/probe6.py`): player 1 jumps
holding fire, lets go of fire for a frame while overlapping player 2, and presses fire with a
direction. Player 1 stops dead partway up the jump (speed zero) and falls straight down
(state `24`); player 2 is pulled 28 pixels left and 20 up to the holding position, then
simply drops, and isn't thrown. `AE` is left pointing at player 2. The same move from a plain
jump (`probe7.py`) holds player 2 for about 20 frames and throws it, as it should. With an
enemy instead of a player what happens to the enemy (which gets bit 1 of `23`, "held", and the
thrower's owner bits) depends on the enemy's own code and wasn't checked.

**How sure:** certain about the path; seen happening between players.

### The muzzle flash overwrites whatever is in its slot

**Where:** `018B08` writes the muzzle flash into `C320` (or `C6E0`) without looking. The hit
spark search `01A21C` starts at that same slot, so a spark made while the player isn't firing
can be sitting there.

**What happens:** if the player fires while a spark is in that slot, the spark vanishes and the
record becomes a muzzle flash. The muzzle flash sets most of its fields again, but not the
animation timing bytes `09` and `0C`, which probably don't matter for its single sprite. A spark
lost a few frames early would hardly show.

**How sure:** certain about the code; the effect wasn't looked for. To see it, log `C320` in a
one-player run where shots hit something and the player stops and starts firing.

### Two-player shots can only hit on alternate frames

**Where:** `019E16`, `019E56`. In a two-player game each player's shots leave the collision
lists every other frame, as well as flickering.

**What happens:** a force shot moves 16 pixels a frame, so it is tested every 32 pixels; a target
thinner than about 32 pixels less the boxes could be passed through. Flame segments touching an
enemy can hit half as often as in one-player games. Whether enemies have hit delays that make
this not matter, and whether the game makes up for it in damage, wasn't checked. This is
probably deliberate, to keep the collision pass and the sprite table within bounds, but it
does mean two-player games play slightly differently.

**How sure:** certain about the code; the effect on hits is unverified.

### Chaser targets can go stale

**Where:** `018DB4`. The shot keeps its target's record address in `4E` and only checks that
whatever is there still has bit 5 of `21` set.

**What happens:** if the target dies and its record is reused for another hittable object
before the shot gives up, the shot follows the new object. Harmless and probably rare.

**How sure:** certain about the code, not seen.

### An input recorder is left in

**Where:** `00F29A`, the input source with `74` = `$10`. When `FF27` is nonzero it reads the pad
and writes it run-length coded (button byte, count) at the pointer in `C2`; when `FF27` is zero
it plays such a recording back into `69`-`6B`.

**What it is:** probably the tool used to record the demo. Where `C2` points and whether the
recording half can be reached in the released game weren't checked.

### Other notes

- Byte `03` bit 6 is the only thing that keeps a new shot from taking an older shot's slot.
  Dust, sparks and shot endings (`01A0E2` sets byte `02` to `$8300`) have it clear and can be
  taken over. The ending also steps the shot back by one frame's movement, to where it was
  before the hit.
- `0189F6` doesn't clear a free slot it hands out, only one it takes over. That is fine because
  removal clears all 96 bytes, but it means every shot's set-up relies on the record being zero.
- Being squeezed between walls on both sides, or between floor and ceiling, takes 20 vitality
  and knocks the player down (`00F6B8`). Probably intended.
- Some of `docs/how-the-game-works.md`'s guesses are off, from what was read here. `01F6F6` (the
  "3,500 not read yet" line) moves all objects by their speeds. `00B188` is not background and
  scrolling but the collision pass (it builds eight lists by bit of byte `21` at `B800`-`BD40`
  and tests them, grabs included). `00A37A` writes scroll values (probably the scrolling, not
  collisions). `00A82A` is the status bar and join-in logic; it copies the pads only for a
  player not in play.

## 8. Open questions

- The meaning of several states (`2C`, `30`, `34`, `5C`, `64`, `68`, `6C`, `74`-`7C`, `84`,
  `8C`, `90`, `9C`-`A4`) and which states the hit, knockdown and death code uses.
- How fixed shot and free shot are told apart in the record. `CA` changed with the choice but
  is probably the character; `9C` (the fire delay) was 4 with free shot and 0 with fixed.
- Whether `7E` really counts hits to a knockdown.
- What the combination shots do frame by frame, and what they cost: no profile has one. A bot
  that picks up weapon items would be needed, or the harness could poke `6E`/`70`/`72` at the
  start of a stage.
- Whether the alternate-frame collisions in two-player games change damage in practice.
- Free RAM for 6.3 and free ROM for 6.1 and 6.2 haven't been looked for.
- Bit 7 of `86` and bits 6, 2, 1 of `96` (aim modes) weren't pinned down.
