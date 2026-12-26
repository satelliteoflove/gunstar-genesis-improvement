# RHDN texts: drafts

Three texts for the release: the hack page's description, the news post, and the Personal
Projects forum post. They are drafts for Chris to edit, with the figures of version 1.1.
The first two are in the third person, as the Immortal's were. The forum doesn't render
Markdown, so the forum post is plain text. The screenshots are listed at the end.

## Hack page description

Gunstar Heroes slows down when there's a lot on the screen, mostly in two-player games and
most of all with the flame weapon. This patch makes the game's own code do the same work in
less time, so it slows down far less often. How the game plays isn't changed.

What's been improved:

- The scrolling background is only rebuilt and sent to the video chip when a new row or
  column comes into view, not on every frame the camera moves.
- The sound driver no longer writes values to the sound chip that it already holds, and
  each piece of music takes less time to play.
- The space shooter's star field and scroll lines are updated eight lines at a time
  instead of one.
- The flame weapon: its segments, its animation and its firing.
- Sprites: the list of things to draw, the sprite layers, the sprite writer, and the
  players' sprites and the graphics sent for them.
- Moving objects, keeping track of objects and shots, collisions, and the check for
  whether something is standing on the ground.
- The status bars, and the reading of the controllers.
- Some bosses' own code: Pinky Roader, the space shooter's boss and the core in the boss
  rush room.
- One bug in the original's sound: now and then a note would go flat for a moment when a
  sampled sound, such as a voice or an explosion, finished playing.

Results, measured by test scripts with two players both holding fire with flame:

- Across the whole game, 6.7% of the original's frames ran late, and 0.18% do with the
  patch. The space shooter stage went from 17.4% to 0.3%, the airship from 9.1% to 0.2%,
  and the jungle from 8.8% to 0.1%.
- The worst places, as late frames out of the 3,600 in a minute: the space shooter's
  hangars went from 1,056 to 2, the boss rush from 851 to 1, the last boss from 806 to 6,
  Pinky Roader from 765 to 5, and the space shooter's boss from 1,214 to 116.
- A second script fought all 27 boss and mid-boss fights the way a player would, aiming at
  the boss and dodging, with two players each holding two flame weapons. 10.8% of the
  frames in those fights ran late in the original, and 0.7% do with the patch.
- With one player using flame, the original had 0.6% of its frames late across the whole
  game, and the patch has 0.03%.

Where it still slows down: the space shooter's boss, in its blue winged form, is one of
the few remaining places where the patch couldn't optimize further to get 100% on-time
frames. With two players using flame it slows down briefly there. With two players there
are also short bursts of slowdown, about a second long, when something big blows up.

Since busy scenes now run at full speed, they come at you faster than they used to.

Every change was checked by running the original and the patched game side by side with
the same button presses and comparing the game's memory after every frame: 330 runs of a
minute each, covering every part of every stage and every boss. The sound was checked by
comparing what the two games send the sound chips through every song and sound effect.
The author played the game through by hand on the patch's first version with one player,
and played the space shooter's boss and the boss rush on this version with two players.

The patch is made for the original ROM, so it can't be combined with other hacks that
change the game's code, such as Gunstar Heroes Plus.

The patched ROM is 128 KB bigger than the original, because the original has almost no
free space. The game checks its whole ROM when it starts, so it takes about a fifth of a
second longer to show its first screen.

The patch was made with Claude, Anthropic's AI model, which wrote most of the code and the
testing tools under the author's direction. Tested in BlastEm, PicoDrive and Genesis Plus
GX. It hasn't been tried on a real Genesis or a flash cartridge, or at 50 Hz. The source
and notes are at https://github.com/satelliteoflove/gunstar-genesis-improvement

## News post

Gunstar Heroes has always slowed down when there's a lot on the screen, mostly in
two-player games and most of all with the flame weapon. The Gunstar Heroes (Genesis)
Improvement Patch makes the game's own code do the same work in less time, so the game
slows down far less often. How it plays isn't changed.

The patch has twenty-two changes to the game's code, and together they save between a
seventh and a quarter of the work in a frame. Among them: the scrolling background is only
rebuilt when a new row or column comes into view, the sound driver no longer rewrites
values the sound chip already holds, the space shooter's star field is updated eight lines
at a time instead of one, and the flame weapon, the sprites, collisions and several bosses
take less time. One bug in the original's sound is also fixed, where a note would now and
then go flat for a moment as a sampled sound finished.

Measured by test scripts with two players both holding fire with flame, 6.7% of the
original's frames ran late across the whole game, and 0.18% do with the patch. Counting
late frames out of the 3,600 in a minute, the boss rush went from 851 to 1, the last boss
from 806 to 6, and the space shooter's boss from 1,214 to 116. In its blue winged form,
that boss is one of the few remaining places where the patch couldn't optimize further to
get 100% on-time frames, and with two players using flame it still slows down briefly.
With one player, the original had 0.6% of its frames late and the patch has 0.03%.

Every change was checked by running the original and the patched game side by side with
the same button presses and comparing the game's memory after every frame, 330 runs of a
minute each across every stage and boss. The author played the game through on the
patch's first version, and played the space shooter's boss and the boss rush on this
version with two players.

The patch was made with Claude, Anthropic's AI model, which wrote most of the code and the
testing tools under the author's direction. It's been tested in BlastEm, PicoDrive and
Genesis Plus GX, but not yet on a real console. The source, the testing tools and a lot of
notes on how the game works are on GitHub:
https://github.com/satelliteoflove/gunstar-genesis-improvement

## Personal Projects forum post

**Gunstar Heroes (Genesis) Improvement Patch**

I've just released a patch for Gunstar Heroes on the Genesis that takes out most of its
slowdown in two-player games.

I know I'm late to the party, but this game is *fantastic*. It's also very, very difficult...you
have to get seriously good to beat it properly. The one thing that holds it back is that the
Genesis can't always keep up with everything it throws on the screen once there are two players
on it, especially with the flame weapon, and when that happens the whole game slows down.

I want to be up front that I built this with Claude, Anthropic's AI model. It wrote most of the
code and the testing tools, working under my direction, and I set the goals and made final
decisions as needed.

The idea was to not change the game at all, just make its code get the same work done in less
time. There was no one big thing, so the patch is twenty-two smaller changes. Here's what got
faster:

- the scrolling background, which was rebuilt on every frame the camera moved instead of only
  when a new row or column came into view
- the sound driver, which kept writing values to the sound chip that it already had
- the space shooter's star field, which was moved one line at a time, 200 lines a frame
- the flame weapon
- sprites, moving objects, collisions and the status bars
- some bosses' own code, like Pinky Roader, the space shooter's boss and the boss rush

Together those save between a seventh and a quarter of each frame's work. We also fixed one
bug in the original, where a note in the music or a sound effect would go flat for a moment
right as a sampled sound finished.

Below are some numbers, just because I think they help put the improvement into perspective.
These are frames that ran late out of the 3,600 in a minute, with two players both holding fire
with flame, measured by scripts that play the same way every time:

Stage 3 (the airship), first minute: 473 in the original, 2 with the patch
Space shooter stage, first minute: 427 and 2
The space shooter's hangars: 1,056 and 2
The boss rush: 851 and 1
The last boss: 806 and 6
The space shooter's boss: 1,214 and 116

That last one is the fight with the most slowdown left. When the boss is in its blue winged
form, it's one of the few remaining places where we couldn't optimize further to get 100%
on-time frames, so with two players using flame it still slows down briefly there.

There's also a second kind of script that fights each boss properly, aiming at it and dodging
what it throws. Across the game's 27 boss and mid-boss fights, with two players each holding
two flame weapons, 10.8% of the frames ran late in the original and 0.7% do with the patch.
What's left is mostly a second or so of slowdown when something big blows up, and honestly I
think that's a nice effect in a spot like that.

This is mostly a two-player patch. With one player using flame, the original only slows down
much in a few places, like the waves of enemies in stage 5 and the space shooter's boss. Across
the whole game it's 0.6% of the frames with one player and 6.7% with two.

Since the whole point was to leave the game alone, most of the work went into proving that.
Every change was checked by running the original and the patched game side by side with the
same button presses and comparing the game's memory after every frame, 330 runs of a minute
each, from every part of every stage and every boss. The one thing that does change is that
scenes that used to slow down now run at full speed, so they're harder than they were.

I played the whole game through on the first version of the patch with one player and a
vitality cheat, and played the space shooter's boss and the boss rush on this version with two
players. It's been tested in BlastEm, PicoDrive and Genesis Plus GX. I haven't been able to try
it on real hardware, so if anyone runs it on a console or a flash cart, or just plays it
through with a friend, I'd really like to hear how it goes.

It's made for the original ROM, so it won't work together with other hacks like Gunstar Heroes
Plus.

The source, the testing tools and a lot of notes on how the game works are on GitHub:
https://github.com/satelliteoflove/gunstar-genesis-improvement

If you run into anything odd, feel free to post here or open an issue there.

## Screenshots

Taken on 2026-11-29 from the patched ROM (the 1.0 build; 1.1 shows the same pictures at the
same frames of game) at the game's own 320 by 224, in `scratch/rhdn/` (kept
out of git, since they're the game's graphics). Apart from the title, each is two players with
flame at the heaviest second of that part of the game in the original, found from the frame
measurements by `tools/harness/heavy_shots.py`. The figure is how long the original's frames
took in that second, as a share of a video frame.

| File | What it shows | Original's frames |
|---|---|---|
| `title.png` | The title screen | |
| `pinky-roader.png` | Stage 1's boss | 122% |
| `mine-long-train.png` | Stage 2, the long train | 109% |
| `seven-force.png` | Stage 2's boss | 96% |
| `airship-climb.png` | Stage 3, the climb | 113% |
| `airship-top-of-climb.png` | Stage 3, the fight at the top of the climb | 117% |
| `airship-helicopter.png` | Stage 3, the run to the boss | 116% |
| `shooter-under-the-big-ship.png` | The space shooter, under the big ship | 120% |
| `shooter-hangars.png` | The space shooter's hangars | 119% |
| `shooter-boss.png` | The space shooter's boss | 126% |
| `boss-rush.png` | The boss rush room, caught in a red flash | 119% |
| `last-boss.png` | The last boss | 121% |

The players' vitality is set to an ordinary amount for the picture; the test runs keep it
topped up.
