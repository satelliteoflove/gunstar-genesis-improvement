# How heavy each weapon setup is

A player holds up to two weapons, so there are 14 setups to compare: the four single weapons
(force, lightning, chaser, flame) and the ten pairs. Before this only the single weapons had
been measured. This note covers all 14 on the airship (stage 2) and the mine (stage 1).

## What was done

The slots are bytes `6E` and `70` of a player's record, holding 4 force, 8 lightning, `C`
chaser and `10` flame, and byte `72` set to 3 means both slots are in use (the code at
`0177EC` checks bit 0 for the first slot and bit 1 for the second; a pair is the same routine
in either order). The weapon screen only lets a player choose one weapon, so
`tools/harness/bot.py` and `load.py` now take `--weapon flame+chaser` (any two of the four
joined by `+`). The game starts as usual with the first weapon chosen, and the harness then
writes the two slots and byte `72` for both players on the first frame of play. Single
weapons and the old command lines work as before; `--weapon2` still means player 2's choice on
the weapon screen.

To check that each pair fires what it should, `scratch/weapons/pairs.py` plays stage 1 with one
player, holds the fire button for a second, and reads the kind of every record in the shot pool
(`BFC0`-`C7FF`). All 14 setups produced the shot kind listed for them in `players.md`
(for example `$17C` for flame + flame, `$188` for lightning + chaser), and the status bar
showed both icons. A four-picture contact sheet for each is in `scratch/weapons/sheet_*.png`
(they show the game, so they stay out of git). The checks that looked at the pool were done by
the script; I looked at one sheet (lightning + chaser) by eye.

The measuring runs are the standard ones: two players, `--style right`, 3,600 frames, seed 1.
`bot.py` (BlastEm) counts late frames, and `load.py` (the profiling core, which is PicoDrive
with our patch) counts late frames and the work done for each frame the game finished, as a
share of a video frame. Both players have the same setup. "Work" in the tables is the average
over seconds 42 to 57, the heavy stretch of the airship, weighted by finished frames; it comes
from the per-second percentages `load.py` prints, which are rounded to whole numbers. Over 100%
means a finished frame took more than a video frame's worth of time, which is what makes
frames late.

## Stage 2 (the airship), seed 1

| Setup | Late frames, BlastEm | Worst second | Late in 42-57 s | Late frames, trace core | Work per finished frame, 42-57 s |
|---|---|---|---|---|---|
| force | 7 | 1 | 2 | 14 | 83% |
| lightning | 37 | 7 | 21 | 47 | 93% |
| chaser | 17 | 4 | 1 | 58 | 82% |
| flame | 403 | 27 | 304 | 423 | 110% |
| force + force | 4 | 1 | 1 | 22 | 86% |
| force + lightning | 17 | 4 | 6 | 31 | 89% |
| force + chaser | 11 | 2 | 1 | 22 | 84% |
| force + flame | 14 | 9 | 0 | 19 | 80% |
| lightning + lightning | 12 | 4 | 2 | 18 | 86% |
| lightning + chaser | 3 | 1 | 0 | 13 | 82% |
| lightning + flame | 18 | 4 | 9 | 29 | 84% |
| chaser + chaser | 21 | 18 | 1 | 11 | 79% |
| chaser + flame | 488 | 29 | 280 | 465 | 107% |
| flame + flame | 670 | 30 | 357 | 662 | 123% |

The same runs with seed 2 (a different random mix of jumps, so a different play-through):

| Setup | Late frames, BlastEm | Worst second | Late in 42-57 s | Late frames, trace core | Work per finished frame, 42-57 s |
|---|---|---|---|---|---|
| force | 9 | 2 | 4 | 15 | 83% |
| lightning | 106 | 9 | 73 | 102 | 95% |
| chaser | 18 | 5 | 9 | 27 | 82% |
| flame | 378 | 27 | 276 | 381 | 107% |
| force + force | 7 | 1 | 2 | 13 | 86% |
| force + lightning | 104 | 13 | 66 | 99 | 92% |
| force + chaser | 52 | 9 | 27 | 37 | 87% |
| force + flame | 6 | 2 | 0 | 18 | 79% |
| lightning + lightning | 13 | 3 | 4 | 17 | 87% |
| lightning + chaser | 2 | 1 | 0 | 13 | 82% |
| lightning + flame | 44 | 5 | 28 | 44 | 87% |
| chaser + chaser | 4 | 1 | 1 | 22 | 72% |
| chaser + flame | 463 | 29 | 329 | 518 | 114% |
| flame + flame | 634 | 30 | 411 | 719 | 122% |

## Stage 1 (the mine), seed 1

| Setup | Late frames, BlastEm | Worst second | Late frames, trace core | Worst second | Work per finished frame, 42-57 s |
|---|---|---|---|---|---|
| force | 0 | 0 | 10 | 1 | 73% |
| lightning | 1 | 1 | 4 | 1 | 68% |
| chaser | 1 | 1 | 10 | 1 | 67% |
| flame | 130 | 21 | 135 | 21 | 87% |
| force + force | 1 | 1 | 7 | 1 | 72% |
| force + lightning | 1 | 1 | 0 | 0 | 67% |
| force + chaser | 1 | 1 | 6 | 1 | 68% |
| force + flame | 0 | 0 | 10 | 1 | 67% |
| lightning + lightning | 1 | 1 | 7 | 1 | 68% |
| lightning + chaser | 121 | 30 | 53 | 13 | 64% |
| lightning + flame | 3 | 2 | 9 | 2 | 70% |
| chaser + chaser | 0 | 0 | 12 | 1 | 66% |
| chaser + flame | 181 | 29 | 422 | 30 | 99% |
| flame + flame | 180 | 28 | 196 | 28 | 87% |

## The worst setups

Flame + flame is the heaviest by a clear margin: 670 late frames on BlastEm against 403 for
a single flame (about two thirds more), and 634 against 378 with seed 2. Its late frames in the
heavy stretch are 357 against 304 for flame. Chaser + flame comes second at 488 (463 with
seed 2), then flame alone. The order was the same in both seeds and on both cores. The trace
core agrees with BlastEm to within about 10% for these three (662 and 465 and 423; 719, 518
and 381 with seed 2).

Everything else on the airship is far lighter. Most setups have fewer than 50 late frames. The
exceptions are lightning, force + lightning and force + chaser, which were light with seed 1 and
reached 100 or so late frames with seed 2 (lightning 106, force + lightning 104, force +
chaser 52, lightning + flame 44). Those are bursty: they depend on how many enemies happen to
be on screen when the bot is shooting, not on the weapon being steadily heavy. The three
setups with flame in them and nothing else with a steady cost stand out the most, and
force + flame and lightning + flame are light even though they contain flame. In the mine the
same three are worst (flame 130, chaser + flame 181, flame + flame 180 on BlastEm), though
there the order of the three differs between the cores, and lightning + chaser had a bad
stretch (121 late on BlastEm, 53 on the trace core) that none of the other runs shows.
I didn't look into why.

## Profiles of the heavy stretch

Profiles of seconds 42 to 58 with the profiling core (`scratch/prof/ship_2p_flame+flame`,
`ship_2p_chaser+flame`; flame is the existing `ship_2p_flame`, and a rerun in
`scratch/weapons/ship_2p_flame_again` came out within 5% of it). Cycles are per finished
frame, taken from `calltree.py --depth 3`: the frame is the call of `000CCA`, the shot walk is
`018BE6` (with its own handler calls under it) and the players are `00F0E2`.

| Setup | Finished frames | Whole frame (`000CCA`) | Shot walk `018BE6` | of it, the shot handlers | Players `00F0E2` |
|---|---|---|---|---|---|
| flame (existing profile) | 676 | 109,279 | 15,408 | 11,511 (11.8 flame segments a frame, `0196F4`, about 970 each) | 16,439 |
| flame (rerun) | 677 | 109,898 | 14,785 | 11,028 | 15,667 |
| flame + flame | 597 | 108,265 | 15,181 | 11,504 (11.8 segments a frame, `019852`, about 976 each) | 13,517 |
| chaser + flame | 675 | 109,290 | 16,505 | 13,241 (13.8 shots a frame, `019B3E`, about 957 each) | 12,176 |

The shot walk costs about the same in all three, 15,000 to 16,500 cycles, and the players cost
less with the pairs (12,000 to 13,500) than with the single flame (15,700 to 16,400). So the
shots and players together come to 28,700 for both pairs and 30,500 to 31,800 for the single
flame, and they don't explain why flame + flame has the most late frames. Each frame the game
finishes costs about 108,000 to 109,000 cycles in every one of the three, so those frames were
all near the limit; flame + flame just finished fewer of them (597 against about 676 in the
16 seconds), which is the late-frame difference showing up. Why it finishes fewer wasn't
worked out here. One possibility is time that isn't counted in the finished frames, since a
frame that runs over spends its remainder in the next video frame's interrupt. The collision
pass `00B188` costs about the same a frame in all three (19,900 for flame + flame, 20,500 for
flame, 22,500 for chaser + flame), so it doesn't account for it either.

## What wasn't checked

- Only seeds 1 and 2 were run, one run each; the late-frame counts move a lot with the
  play-through (lightning went from 37 to 106), so differences of a few dozen frames between
  setups mean little. The three flame setups are separated from the rest by hundreds.
- The two cores don't play the same game after the first few seconds (the bot's shots and the
  enemies' timing drift apart), so a stage 1 setup can look different on each.
- Each player is given the same setup. Mixed setups (one player with flame, one with force)
  weren't tried.
- No profile was recorded for the light setups, so the figures above can't say how much they
  save compared with flame.
- Items in the real game change the weapons only by pickup, and the harness skips that by
  writing the bytes. The status bar icons were redrawn (bit 0 of byte `81`); nothing else in
  the player's record was changed.
- The shot handler calls for chaser + flame were counted as the one routine `019B3E`; the
  pair's shots from both weapons run through it.
