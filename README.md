# Gunstar Heroes: a Genesis performance patch

Gunstar Heroes is known for slowing down when the screen fills with enemies and explosions.
This project is working out why, routine by routine, with the aim of a patch that reduces
or removes the slowdown on a stock Genesis.

It's at the analysis stage: the game runs under a test harness, slowdown can be measured and
reproduced, and the code is being read and written up. Nothing in the game has been changed
yet. `docs/how-the-game-works.md` has what's known, `TODO.md` what's next, and `docs/bugs.md`
the bugs found in the original along the way.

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

Everything we write is tracked: tools, notes, and later the patch's source. The game isn't,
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
