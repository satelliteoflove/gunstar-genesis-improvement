# Gunstar Heroes: a Genesis performance patch

Gunstar Heroes is known for slowing down when the screen fills with enemies and explosions,
and it does so mostly in two-player games. This project worked out why, routine by routine,
and patches the game's code so that it gets the same work done in less time on a stock
Genesis. Nothing about how the game plays is changed. With one player the original rarely
slows down, so the patch is mostly an improvement for two.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/frame-times-dark.svg">
  <img src="docs/img/frame-times-light.svg" width="760" alt="Chart: the share of frames by how long their work takes, across the whole game with two players using flame. The original's frames are most often 80% to 95% of a video frame, and 6.7% of them run past 100%. The patched game's are most often 50% to 80%, and 0.18% run past 100%.">
</picture>

The game does a frame's work (reading the controllers, moving everything, building the
picture) once for each video frame, a 60th of a second. A frame whose work takes longer
than that is late: the old picture stays up for a second video frame, and the game runs
that much slower. That's all the slowdown is. The chart is a minute of play from the start
of each of the game's 66 sections, every stretch of every stage and every boss, with two
players both holding fire with flame, which is about the hardest thing you can ask of the
game. Each game plays for the same minute, and every frame it plays is counted: 222,000
frames of game for the original and 236,000 with the patch, which gets further because it
loses fewer. In the original, 6.7% of them were late; with the patch, 0.18% are, and the
usual frame has a third of a video frame to spare.

The slowdown isn't spread evenly, so the averages hide how bad the worst places were. In
the original's fight with the space shooter's boss, more than half of the frames were
late. It is also mostly a two-player problem. The same test with one player using flame
has 0.6% of the original's frames late and 0.03% of the patched game's, and the original
only slows down much in a handful of places.

Those figures come from test scripts that hold right and fire and jump now and then.
`docs/fights.md` has the game's 27 boss and mid-boss fights played the way a player would play them, by a
script that aims and dodges, on the original and on the patch: with two players each
holding two flame weapons, 10.8% of the frames in those fights were late in the original
and 0.7% are with the patch. What's left is short bursts, about a second at a time, when
something big blows up.

`docs/optimizations.md` has the figures scene by scene, each change, what it saved
and how it was shown to leave the game the same; `docs/how-the-game-works.md` has what was
learned about the game; `docs/bugs.md` has the bugs found in the original along the way,
one of which (a sound glitch) the patch fixes.

    tools/build_rom.py          # build/gunstar-patched.md, from your own copy of the ROM
    tools/make_bps.py           # build/Gunstar-Heroes-Genesis-Improvement-v1.1.bps

The patched ROM is 1,179,648 bytes; the original has only about 2.6 KB free, and the new
code is about 24 KB. This is version 1.1 of the patch: twenty-two changes to the game's
code, one bug fix, and a line on the title screen with the patch's version. The patch
itself, a BPS file, is on the [releases page](https://github.com/satelliteoflove/gunstar-genesis-improvement/releases),
and `docs/release/` has its readme.

## The ROM

The work is on one dump, Gunstar Heroes (USA):

| | |
|---|---|
| Size | 1,048,576 bytes |
| SHA-256 | `f177810ce614be21c1a9214c0ca4d8f8d357b04a497c02fae185e4b2f97b6b87` |
| CRC32 | `b813cf0d` |

Put your own copy in the top folder as `Gunstar Heroes (USA).md` and check it:

    tools/romcheck.py

## What's kept in the repository

Everything we write is tracked: tools, notes and the patch's source (`patch/`). The game isn't,
and neither is anything made from it. `.gitignore` keeps out the ROM, disassembly listings,
saved states, screenshots and recordings. Addresses, hashes and our own descriptions of how
the game works are fine to track; stretches of the game's code or data are not.

## The test harness

It runs the game headless through libretro cores: BlastEm's for timing, and a build of
PicoDrive with a profiler added for seeing where the time goes. It came from the
[Immortal patch](https://github.com/satelliteoflove/immortal-genesis-improvement) and is
described there in more detail.

    make                                   # build/runner
    tools/harness/get_blastem.sh           # BlastEm's libretro core, into build/cores/
    tools/harness/get_picodrive.sh         # PicoDrive's source and core, into build/
    tools/harness/build_trace_core.sh      # PicoDrive with the profiler
    tools/disasm.py --prof FILE...         # writes disasm/, which git ignores

    tools/harness/bot.py STAGE FRAMES      # a crude player; prints late frames each second
    tools/harness/load.py STAGE FRAMES     # work done per frame, on the profiling core
    tools/harness/calltree.py CALLS        # a profile as a tree of calls
    tools/harness/hot.py PROFILE           # a profile by routine

Each tool's own help says more.
