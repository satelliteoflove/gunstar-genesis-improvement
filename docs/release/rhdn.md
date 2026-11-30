# RHDN texts: drafts

Three texts for the release: the hack page's description, the news post, and the Personal
Projects forum post. They are drafts for Chris to edit, with the figures of version 1.1. The first two are in the third
person, as the Immortal's were. The screenshots are listed at the end.

## Hack page description

Gunstar Heroes puts more on the screen than most Genesis games, and with two players the
console can't always keep up with it. The game is meant to update 60 times a second. When a
frame's work takes too long, that frame is shown twice and everything slows down. Playing alone
you'll rarely see it. With two players it happens through much of the game, most of all with
the flame weapon, and in the worst boss fights half of the frames ran late.

This patch makes the game's own code do the same work in less time. It is mostly an improvement
for two-player games: with one player the original only slows down in a few places, and while
the patch takes most of that away too, you may not notice the difference. It doesn't change how
the game plays: enemies, weapons, damage, stages and bosses are all as they were. Because it
now runs at full speed where it used to slow down, busy scenes are faster than you may
remember, and harder for it.

The patch was made with Claude, Anthropic's AI model, which wrote most of the code and the
testing tools under the author's direction. The author played the game through on the patch's
first version; the changes made since then were checked by the test scripts.

What it changes:

- Much less slowdown with two players. It was measured with test scripts that play the same way
  every time, with two players both holding fire with the flame weapon, which is about the
  hardest thing you can ask of the game. Across the whole game, 6.7% of the original's frames
  ran late, and 0.18% do with the patch. The space shooter stage went from 17.4% to 0.3%, the
  airship from 9.1% to 0.2%, and the jungle from 8.8% to 0.1%.
- The slowdown came in patches, and the worst of them were boss fights. Counting late frames
  out of the 3,600 in a minute: the space shooter's hangars went from 1,056 to 2, the boss rush
  from 851 to 1, the last boss from 806 to 6, and Pinky Roader from 765 to 5.
- The space shooter's boss has the most slowdown left, when both players use flame, or flame
  together with a second weapon. That fight went from 1,214 late frames a minute to 116. With
  other weapons it is at or near full speed.
- The boss fights were also measured the way they're meant to be played. A second kind of
  script fought each of the game's 27 boss and mid-boss fights like a player would, aiming at
  the boss and getting out of the way of its attacks, with no cheats. With two players each
  holding two flame weapons, the heaviest setup there is, 10.8% of the frames in those fights
  ran late in the original, and 0.7% do with the patch. What is left comes in short bursts,
  about a second at a time, when something big blows up.
- With one player, less changes, because there was less to fix. With one player using flame,
  0.6% of the original's frames ran late across the whole game, and 0.03% do with the patch.
  The original only slows down much in a few places, such as the waves of enemies in stage 5
  and the space shooter's boss (255 late frames a minute in the original, 2 with the patch).
  In a full play-through by hand with one player, on the patch's first version, no slowdown
  stood out anywhere.
- One bug in the original's sound is fixed. Now and then a note in the music or a sound effect
  would go flat for a moment when a sampled sound, such as a voice or an explosion, finished
  playing. Whether it happened depended on very exact timing, so it came and went.

How it was checked: every change was tested by running the original and the patched game side
by side with the same button presses and comparing the game's memory after every frame. The
final patch went through 330 such runs of a minute each, covering every part of every stage
and every boss with five different sets of weapons, about 1.1 million frames in all. The sound
was checked separately, by comparing what the two games tell the sound chips through every
song and sound effect.

The patched ROM is 1,179,648 bytes, 128 KB bigger than the original, because the original has
almost no free space. The game checks its whole ROM when it starts, so it takes about a fifth
of a second longer to show its first screen.

Tested in the emulators BlastEm, PicoDrive and Genesis Plus GX. It hasn't been tried on a real
Genesis or a flash cartridge, or at 50 Hz. The source and notes are at
https://github.com/satelliteoflove/gunstar-genesis-improvement

## News post

Gunstar Heroes is one of the busiest games on the Genesis, and in a two-player game it has
always paid for that with slowdown. The game is meant to update 60 times a second, and when a
frame's work takes too long the whole game slows down for it. Playing alone you'll rarely see
it. With two players, and most of all with the flame weapon, it happens through much of the
game. The Gunstar Heroes (Genesis) Improvement Patch goes after that slowdown by making the
game's own code faster, and it leaves the rest of the game alone.

There turned out to be no single cause. The game rebuilt the edge of its scrolling background
and sent it to the video chip on every frame the camera was moving, though a new row or column
only comes into view every 8 or 16 pixels. The sound driver wrote values to the sound chip that
the chip already held, and each of those writes is slow. On the space shooter stage it moved
all 200 lines of the star field one line at a time. Each segment of a flame shot ran as a
string of calls to small routines. The patch has twenty-two changes of that kind, and together
they save between a seventh and a quarter of the work in a frame.

It was measured with test scripts that play the same way every time, with two players both
holding fire with the flame weapon. Across the whole game, 6.7% of the original's frames ran
late, and 0.18% do with the patch. The slowdown came in patches, though, and the worst were
much worse than that. In the original's space shooter stage, 17.4% of the frames were late, and
in the fight with its boss more than half were. Counting late frames out of the 3,600 in a
minute, the boss rush went from 851 to 1 and the last boss from 806 to 6. The space shooter's
boss has the most slowdown left with flame: it went from 1,214 to 116.

Those scripts only hold right and fire and jump now and then, so the boss fights were also
measured the way they're meant to be played. A second kind of script fought each of the game's 27 boss and
mid-boss fights like a player would, aiming at the boss and getting out of the way of its
attacks, with no cheats. With two players each holding two flame weapons, the heaviest setup
there is, 10.8% of the frames in those fights ran late in the original, and 0.7% do with the
patch. What is left comes in short bursts, about a second at a time, when something big blows
up.

With one player there was much less to fix. The original has 0.6% of its frames late across the
whole game with one player using flame, and the patched game 0.03%. The author played the whole
game through with one player on the patch's first version and didn't notice any slowdown, but
a single player may not notice much of it in the original either, outside a few places.

The game itself isn't changed. Every change was checked by running the original and the patched
game side by side with the same button presses and comparing the game's memory after every
frame, 330 runs of a minute each across every stage and boss. One thing does follow from the
speed, though: scenes that used to slow down now run at full speed, so they come at you faster
than you may remember.

One bug from the original is fixed along the way. Now and then a note in the music or a sound
effect would go flat for a moment when a sampled sound finished playing, because of a small
mistake in how the game's two processors share the sound chip.

The patch was made with Claude, Anthropic's AI model, which wrote most of the code and the
testing tools under the author's direction, and the author played the game through on the
patch's first version. It's been tested in the emulators BlastEm, PicoDrive and Genesis Plus GX, but
not yet on a real console. The source, the testing tools and a lot of notes on how the game
works are on GitHub: https://github.com/satelliteoflove/gunstar-genesis-improvement

## Personal Projects forum post

**Gunstar Heroes (Genesis) Improvement Patch**

I've just released a patch for Gunstar Heroes on the Genesis that takes out most of its
slowdown in two-player games, and I wanted to say a bit about how it went.

I know I'm late to the party, but this game is *fantastic*. It's also very, very difficult...you
have to get seriously good to beat it properly. The one thing that holds it back is that the
Genesis can't always keep up with everything it throws on the screen once there are two players
on it, especially with the flame weapon, and when that happens the whole game slows down.

I want to be up front that I built this with Claude, Anthropic's AI model. It wrote most of the
code and the testing tools, working under my direction, and I set the goals and made final
decisions as needed. I also played the whole game through on the first version of the patch.

The idea was simple: don't change the game at all, just make its code get the same work done in
less time. That meant reading a lot of the game's code and measuring where each frame's time
went. There was no one big thing. The game rebuilt the edge of the scrolling background and
sent it to the video chip on every frame the camera moved, when a new row or column only comes
into view every 8 or 16 pixels. The sound driver kept writing values to the sound chip that the
chip already had, and every one of those writes is slow. The space shooter stage moved its star
field one line at a time, 200 lines a frame. Flame shots ran through a string of little
routines for every segment. There are twenty-two changes like that in the patch, and together
they save between a seventh and a quarter of each frame's work.

Below are some numbers, just because I think they help put the improvement into perspective.
These are frames that ran late out of the 3,600 in a minute, with two players both holding fire
with flame, measured by scripts that play the same way every time:

Stage 3 (the airship), first minute: 473 in the original, 2 with the patch
Space shooter stage, first minute: 427 and 2
The space shooter's hangars: 1,056 and 2
The boss rush: 851 and 1
The last boss: 806 and 6
The space shooter's boss: 1,214 and 116

That last one is the fight with the most slowdown left, if both players use flame.
Nothing big is left in it to fix; the time is spread thin across everything the game does
there.

Those scripts just hold right and fire and jump now and then, which isn't how anybody plays a
boss.
So there's a second kind of script that fights each boss properly, aiming at it and dodging
what it throws, with no cheats. Across the game's 27 boss and mid-boss fights, with two players
each holding two flame weapons (the heaviest setup there is), 10.8% of the frames ran late in
the original and 0.7% do with the patch. What's left is mostly a second or so of slowdown when
something big blows up, and honestly I think that's a nice effect in a spot like that.

One thing the testing made clear is that this is mostly a two-player patch. With one player
using flame, the original only slows down much in a few places, like the waves of enemies in
stage 5 and the space shooter's boss. Across the whole game it's 0.6% of the frames with one
player and 6.7% with two. I played it through with one player, in BlastEm, and didn't notice
any slowdown, but if you only ever play alone, I'm not sure how much of a difference you'll
see. If you play it with a friend, you should.

Since the whole point was to leave the game alone, most of the work went into proving that.
Every change was checked by running the original and the patched game side by side with the
same button presses and comparing the game's memory after every frame. The finished patch went
through 330 of those runs, a minute each, from every part of every stage and every boss, about
1.1 million frames. The one thing that does change is a consequence of the speed: scenes that
used to slow down now run at full speed, so they're harder than they were.

We did fix one bug in the original. Every so often a note in the music or a sound effect would
go flat for a moment right as a sampled sound finished. The game's two processors share the
sound chip, and there was one spot where they could step on each other.

I should say that I played it through with a vitality cheat on, since I was testing the patch
and not my own skill. It's been tested in BlastEm, PicoDrive and Genesis Plus GX. I haven't been
able to try it on real hardware, and I haven't played it two-player by hand, so if anyone runs
it on a console or a flash cart, or just plays it through with a friend, I'd really like to
hear how it goes. The source, the testing tools and a lot of notes on how the game works are on
GitHub: https://github.com/satelliteoflove/gunstar-genesis-improvement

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
