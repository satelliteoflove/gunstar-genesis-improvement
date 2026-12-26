# RHDN texts: drafts

Three texts for the release: the hack page's description, the news post, and the Personal
Projects forum post, with the figures of version 1.1. The first two are in the third
person, as the Immortal's were; the forum post is in Chris's own voice. The screenshots are
listed at the end. The comparison video, for the hack page's video link, is https://youtu.be/p10LTjgVOiA.

## Hack page description

Gunstar Heroes is a technically and artistically ambitious game, and it
sometimes slows down when there's a lot on the screen, most notably in two-player games.
Slowdowns are even more obvious when the players are using "busy" weapons, like the flame weapon.
This patch optimizes various routines for performance, so the game can do the same work in
less time, slowing down far less often. The ROM is slightly bigger, and that takes it over the original
8 Mbit ROM size. Multiple functions grew in size as the code was specifically optimized for speed. Importantly,
how the game plays isn't changed.

What's been improved:

The Genesis has a 60th of a second to do the work for each frame. When the work takes
longer, the frame runs late and the game slows down. Each change below takes time out of
that work, either by skipping work whose result was already there or by doing the same
work with fewer steps around it. The percentages are how much of a frame's time each one
saves.

- The scrolling background. On every frame the camera moved, the game rebuilt the next row
  or column of the background and sent it to the video chip. A new one only comes into
  view every 8 or 16 pixels, so nearly all of that rewrote what was already there. The
  patch skips a rebuild that would repeat the last one. It saves up to 5% wherever the
  screen scrolls, and by itself it took the mine from 238 late frames a minute to 47.
- The sound driver. Writing to the sound chip is slow, because the processor has to wait
  for the chip, and most of the driver's writes gave the chip a value it already had. The
  flame's sound effect, for example, starts over every few frames while fire is held, and
  each time it loaded all 26 of its instrument's settings again. The patch keeps track of
  what the chip holds and skips writes that wouldn't change anything. The driver's work on
  the music is also trimmed, mostly on the frames where no new note plays. Together that's
  4% to 5%, in every stage.
- The space shooter's star field. The stars are 200 lines of the background, each scrolled
  by its own amount, and every frame the game moved them one line at a time. The sum for
  each line is small, so most of the time went to the steps around it: fetching the line's
  position, storing it back and going round the loop again. The patch does the same sums
  eight lines at a time, fetching and storing eight positions with one instruction each,
  so those steps happen 25 times a frame instead of 200. About 3% in that stage.
- The space shooter's scroll lines. The game also wrote the foreground's position into all
  224 lines of the scroll table every frame. In that stage the camera moves a quarter of a
  pixel a frame, so three times out of four it wrote the number that was already there.
  The patch skips the rewrite when nothing has changed. About 2% in that stage.
- The flame weapon. With two players a flame can be a dozen segments, and every frame each
  one's code ran as a string of calls to small shared routines, looking up the player it
  belongs to four times. Each call takes time to go to and come back from. The patch puts
  those routines' instructions straight into the segment's code and looks the player up
  twice. The step that runs while fire is held got the same treatment. About 2% with two
  flame players.
- Lightning and chaser together. That pair's shots, about fourteen on screen with two
  players, were built the same way as the flame's segments and got the same fix. About
  1.5% with two players using it.
- Sprites. The game builds its list of sprites from scratch every frame, so anything it
  repeats for each sprite adds up quickly. For every piece of an object it checked whether
  the object was flipped, though the answer is the same for all of its pieces. It emptied
  and joined all 64 of its sprite layers, though a busy frame uses about ten. And it sent
  each of the space shooter boss's two dozen pieces through the routine for objects made
  of many sprites, setting that up each time to draw a single one. The patch checks once,
  skips what's empty and draws single sprites directly. The commands that copy a player's
  new picture to the video chip are also built in fewer steps. About 2%, and more at the
  space shooter's boss.
- Objects and collisions. Every frame the game checks all 64 slots for objects, though
  most are empty, and the patch makes an empty slot about half as costly to check. Before
  testing collisions the game sorts every object into lists, testing eight settings one at
  a time and checking for flips at each edge of each hit box; the patch picks the lists in
  one step and checks for flips once. Most objects move themselves, and the game's check
  for the ones it moves now passes the rest by in one step. Players and soldiers ask what
  kind of ground is under them ten to twenty times a frame, each time through three
  routines nested in each other, and getting in and out of those took more than half as
  long as the lookup itself; now it's one routine. Together 2% to 3%.
- The status bars and the controllers. Each player's status bar went through seven calls
  every frame, though four of them only do anything right after a weapon is picked up, and
  each controller's buttons were read through three calls to a tiny routine. Both now run
  the usual case straight through. Under 1%, but in every frame of every stage.
- Some bosses' own code. Pinky Roader shifts two tables of 256 entries along by one entry
  on most frames of its fight, one entry at a time; the patch moves 56 bytes at a time,
  which saves almost 4% there. The boss rush's core keeps a record of the last 160 places
  its chain's head has been and shifted all of it along by one every frame, again an entry
  at a time, and it redrew its own middle through a general-purpose routine. The patch
  moves the record in large blocks and writes the middle directly, which saves a tenth of
  a frame while the chain is out and took the boss rush from 851 late frames a minute to 1.
  The space shooter's boss only got small savings, since most of its time goes to math
  that has to be done, and that's why it has the most slowdown left.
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

There are a few places where it still slows down: the space shooter's boss (specifically in
its blue winged form) is one of the few remaining places where, after consideration, it was decided
it wasn't practical to optimize/modify the code enough to get 100% on-time
frames. With two players using flame it slows down briefly there. With two players there
are also short bursts of slowdown (maybe a second long) when something big blows up.

Since busy scenes now run at full speed, they come at the player faster than they used to.
However, this is the speed any player should be accustomed to from playing single-player.

The patch's version is shown on the title screen, under the copyright line.

Numerous tests were run against the original and patched version to ensure the game plays
the same after patching. The author played the game through by hand on the patch's first
version with one player, and played the space shooter's boss and the boss rush on version 1.1
with two players.

The patch is made for the original ROM, so it can't be combined with other hacks that
change the game's code (yet), such as Gunstar Heroes Plus.

The patched ROM is 128 KB bigger than the original, because the original has almost no
free space. The game checks its whole ROM when it starts, so it takes about a fifth of a
second longer to show its first screen.

A video of six of the heaviest fights, with the original and the patched game side by
side: https://youtu.be/p10LTjgVOiA

The patch was made with Claude, Anthropic's AI model, which wrote most of the code and the
testing tools under the author's direction. Tested in BlastEm, PicoDrive and Genesis Plus
GX. It hasn't been tried on a real Genesis or a flash cartridge, or at 50 Hz (PAL). The source
and notes are at https://github.com/satelliteoflove/gunstar-genesis-improvement

## News post

Gunstar Heroes is an incredibly ambitious game for the Genesis/Mega Drive, and it sometimes
slows down when there's a lot on the screen, mostly in two-player games and most of all
when both players use "busy" weapons like the flame. The Gunstar Heroes (Genesis) Improvement Patch
optimizes multiple routines throughout the game, doing the same work in less time, so the game
slows down far less often. How the game plays isn't changed.

The patch has twenty-two changes to the game's code, and together they save between a
seventh and a quarter of the work in a frame. Among them: the scrolling background is only
rebuilt when a new row or column comes into view, the sound driver no longer rewrites
values the sound chip already holds, the space shooter's star field (200 lines, each scrolled by its own amount) is updated eight
lines at a time, so the steps around each line's small sum happen an eighth as often, and the flame weapon, the sprites, collisions and several bosses
take less time. One bug in the original's sound is also fixed, where a note would now and
then go flat for a moment as a sampled sound finished. Apart from a line on the title
screen with the patch's version, the graphics, music and sound are the game's own.

Measured by test scripts with two players both holding fire with flame, 6.7% of the
original's frames ran late across the whole game, and 0.18% do with the patch. Counting
late frames out of the 3,600 in a minute, the boss rush went from 851 to 1, the last boss
from 806 to 6, and the space shooter's boss from 1,214 to 116. The space shooter boss sequence
no longer slows down as much, but that boss is one of the few remaining places where it wasn't practical to optimize further to get
100% on-time frames, and with two players using flame it still
slows down briefly. With one player, the original had 0.6% of its frames late and the patch has 0.03%.

Every change was checked by running the original and the patched game side by side with
the same button presses and comparing the game's memory after every frame, 330 runs of a
minute each across every stage and boss. The author played the game through on the
patch's first version, and played the space shooter's boss and the boss rush on the 1.1
version with two players.

A video of six of the heaviest fights, with the original and the patched game side by
side: https://youtu.be/p10LTjgVOiA

The patch was made with Claude, Anthropic's AI model, which wrote most of the code and the
testing tools under the author's direction. It's been tested in BlastEm, PicoDrive and
Genesis Plus GX, but not yet on a real console. The source, the testing tools and a lot of
notes on how the game works are on GitHub:
https://github.com/satelliteoflove/gunstar-genesis-improvement

## Personal Projects forum post

Plain text: the forum doesn't render Markdown.

Gunstar Heroes (Genesis) Improvement Patch

I've just released a patch for Gunstar Heroes on the Genesis that takes out most of the
slowdown, which is worst in two-player games.

I know I'm late to the party, but this game is *fantastic*. It's an ambitious game by any
reasoning, with solid art and music, tight controls, and demanding and frantic gameplay.
Gunstar Heroes throws a *lot* on the screen. The one thing that holds it back is that the
Genesis can't always keep up once there are two players going, especially with the flame
weapon, and when that happens the whole game slows down.

I want to be up front that I built this with Claude, Anthropic's AI model. It wrote most of
the code and the testing tools, working under my direction, and I set the goals and made
final decisions as needed. I feel like code optimization is one area AI tools are particularly
well-suited.

The patch is utterly "vanilla", in that there are no gameplay changes at all; it just makes the
game's own code get the same work done in less time. There wasn't one big fix, so it's
twenty-two smaller ones. Some examples of what was slow:

- the scrolling background got rebuilt on every frame the camera moved, instead of only
  when a new row or column of tiles came into view
- the sound driver kept writing values to the sound chip that it already had, and those
  writes are slow since the main CPU has to wait on the YM2612
- the space shooter's star field got moved one line at a time, 200 lines a frame, and so a lot
  of time went to the steps around each line's small sum

The patch also fixes one bug in the original, where a note in the music or a sound effect
would go flat for a moment right as a sampled sound finished. It's almost unnoticeable, but
hopefully nobody will have a problem with that.

Below are some numbers, just because I think they help put the improvement into
perspective. These are late frames out of the 3,600 in a minute, with two players both
holding fire with flame:

Stage 3 (the airship), first minute: 473 in the original, 2 with the patch
Space shooter stage, first minute: 427 and 2
The space shooter's hangars: 1,056 and 2
The boss rush: 851 and 1
The last boss: 806 and 6
The space shooter's boss: 1,214 and 116

If you'd rather see it than read numbers, here's a video of six of the heaviest fights,
the original and the patched game side by side, with the frame rate under each:
https://youtu.be/p10LTjgVOiA

That last one has the most slowdown left. When the boss is in its blue winged form, it's one
of the few remaining places where I couldn't optimize further to get 100% on-time frames,
so with two players using flame it still slows down briefly there. The rest of that boss
fight is solid, but in the blue winged form the boss goes from 15 to 29 pieces, and there's
a bunch of math that has to get processed. There are also some short bursts of slowness with
two players when something big blows up, and honestly I think that's a nice effect in situations
like that, so I left them alone.

With one player the original only slows down in a few places, so if you only ever play
alone you might not notice much of a difference. If you play with a friend, you should definitely
notice an improvement.

Since the whole point was to leave the game alone, a lot of the work went into proving it.
Every change was checked by running the original and the patched game side by side with
the same button presses and comparing the game's memory after every frame, across every
stage and every boss. The one thing that does change is that busy scenes now run at full
speed, so maybe they're a bit harder in two-player than you might remember. But, I think it's fine
because it's the same speed you'd have experienced if you were to play solo.

I played the whole game through with one player (with a vitality cheat, since I was
testing the patch and not my own pathetic skills), and I played the space shooter's boss and the
boss rush with two players by having one controller drive both. It's been tested in
BlastEm, PicoDrive and Genesis Plus GX, but I haven't been able to try it on real hardware,
so if anyone runs it on a console or a flash cart, or plays it through with a friend, I'd
really like to hear how it goes!

One more thing: since the patch is made for the original ROM, it won't work together with
hacks that change the game's code, like XeroShinobi's Gunstar Heroes Plus. I think adding
or changing features and optimizing for performance are both perfectly valid ways to hack a
game, and Plus is worth a look if you want the new features. The two patches aren't mutually
exclusive in terms of functionality, and my initial review showed that if a combined patch
is desired, it should be reasonably easy to make.

The source, the testing tools and a lot of notes on how the game works are on GitHub:
https://github.com/satelliteoflove/gunstar-genesis-improvement

If you run into anything odd, feel free to post here or open an issue there.

## Screenshots

Taken on 2026-11-29 from the patched ROM (the 1.0 build; 1.1 shows the same pictures at the
same frames of game, and the title was taken again on 2026-12-25 to show the version mark) at the game's own 320 by 224, in `scratch/rhdn/` (kept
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
