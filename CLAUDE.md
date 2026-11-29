# Gunstar Heroes: a Genesis performance patch

The goal is to reduce or remove the slowdown in Gunstar Heroes (USA) for the Sega Genesis,
and any other performance problems, by understanding the game's code closely and optimizing
it. Bugs found along the way are written up in `docs/bugs.md` for Chris to decide on; they
aren't fixed without asking. The sister project is `~/Documents/repos/immortal-genesis-improvement`,
which the test harness came from.

## Rules for this repository

- **The game stays out of git.** The ROM (`Gunstar Heroes (USA).md`, in the top folder),
  anything built from it, disassembly listings, saved states, screenshots and recordings are
  all ignored by `.gitignore`. Addresses, hashes and our own descriptions of how the game works
  are fine to track. Don't paste stretches of the game's code or data into tracked files.
- `build/`, `disasm/` and `scratch/` are ignored. Anything showing or holding the game goes in
  `scratch/`.
- Work on a branch, commit after each working step, and push (the remote is the private
  GitHub repository `satelliteoflove/gunstar-genesis-improvement`).
- Write American English, in plain sentences a reader who wasn't there can follow.
- When an optimization lands, write it up in `docs/optimizations.md` in the same piece of
  work: what was slow, the change, before and after numbers, how it was proven.
- Every change to the game has to be shown not to change what the game does, only how long
  it takes. Compare against the original ROM.

## Layout

- `docs/how-the-game-works.md`: the frame's structure, objects, sprites, where time goes.
- `docs/notes/`: one file per subsystem, in more depth.
- `docs/bugs.md`: bugs and oddities found in the original game.
- `TODO.md`: what's being worked on and what's left.
- `tools/disasm.py`: writes `disasm/gunstar.dis` (pass `--prof scratch/prof/*.prof`; regenerate it with new profiles before replacing code
  it hasn't reached).
  `tools/entries.txt` lists entry points it can't find itself. `tools/peek.py ADDRESS`
  disassembles any stretch straight through.
- `patch/`: the patch's own 68000 code, one file for each optimization. `tools/build_rom.py`
  assembles it (GNU as, fetched by `tools/get_binutils.sh`) into `build/gunstar-patched.md`.
- `docs/optimizations.md`: each change, what it saved and how it was proven.
- `tools/harness/`: the headless test harness. `make` builds `build/runner`.

## Commands

    make                                        # build/runner
    tools/romcheck.py                           # is this the right ROM?
    tools/harness/bot.py 2 3600 --players 2 --weapon flame --style right    # late frames, BlastEm
    tools/harness/load.py 2 3600 --players 2 --weapon flame --style right   # work per frame
    tools/harness/bot.py 2 3600 --core trace --players 2 --weapon flame --style right \
        --prof scratch/prof/x.prof --window 42:58                           # profile a stretch
    tools/harness/calltree.py scratch/prof/x.prof.calls --depth 3           # time as a call tree
    tools/harness/hot.py scratch/prof/x.prof                                # routines by own time
    tools/harness/hot.py scratch/prof/x.prof --inside 1c32                  # one routine's instructions
    tools/harness/hot.py x.prof --symbols build/gunstar-patched.sym         # a patched ROM's profile (bot.py --rom)
    tools/build_rom.py                          # build/gunstar-patched.md (--only NAME for one piece)
    tools/harness/same.py --rom-b build/gunstar-patched.md --stage 2 --players 2 --weapon flame \
        --style right --frames 3600             # does it still play the same game?
    tools/harness/same.py --rom-b build/gunstar-patched.md --movie scratch/fights/5-09-2p-flame+flame.json   # the same test over a pilot's fight
    tools/harness/work.py "Gunstar Heroes (USA).md" build/gunstar-patched.md --stage 2 --players 2 \
        --weapon flame --style right            # work per frame, before and after
    tools/harness/sections.py                   # the 66 sections; --section N on bot, load, same, work
    tools/harness/prove.py build/gunstar-patched.md     # same.py on every section, five ways (over an hour)
    tools/harness/soundtest.py build/gunstar-patched.md --fixed   # every song and effect: same chip state?
    tools/make_bps.py                           # build/Gunstar-Heroes-Genesis-Improvement-v1.1.bps, checked by applying it
    tools/frame_times.py                        # every frame's work in all 66 sections, both ROMs (docs/data/)
    tools/readme_chart.py                       # the README's chart from that (docs/img/)
    tools/harness/heavy_shots.py 5-7 2-1        # screenshots at a section's heaviest second (scratch/rhdn/)
    tools/harness/video.py --stage 5 --section 7 --players 2 --weapon flame   # both ROMs side by side (scratch/video/)
    tools/harness/pilot.py --out scratch/boss/m.json    # fight the stage 6 boss properly; writes the buttons as a movie
    tools/harness/pilot_replay.py scratch/boss/m.json build/gunstar-patched.md   # the same fight on both ROMs
    tools/harness/video.py --movie scratch/boss/m.json  # and recorded side by side
    tools/harness/reel.py                               # the showcase reel: six fights side by side, with cards (scratch/video/gunstar-reel.mp4)
    tools/harness/pilot.py --stage 0 --section 7 --players 1    # any section's fight, on foot or in the ship
    tools/harness/pilot.py --stage 4 --section 4 --limit 600    # stop after so many frames of game; --until 30 flies on to that step
    tools/harness/fights.py --rom ROM --tag NAME        # every fight, one player and two, original against ROM
    tools/fights_table.py                               # docs/fights.md from those (tags v1.0 and v1.1)
    tools/harness/pilot.py --core trace --rom build/gunstar-patched.md --out scratch/boss/t.json   # a fight to profile
    tools/harness/pilot_replay.py scratch/boss/t.json --prof scratch/prof/x.prof --window 29:35    # its profile
    tools/harness/transplant.py MOVIE ROM FRAME FRAMES PROF TRACE_STATE   # profile a stretch of a BlastEm movie (its help says how)
    tools/harness/work.py ROM ROM2 --movie scratch/fights/5-07-2p-flame+flame.json --out FILE   # each frame's work through a pilot's fight
    tools/peek.py -p 100000 40                  # disassemble the patched ROM

Stages are numbered 0 to 3 as the stage select lists them. BlastEm's core is the reference
for whether a frame is late. The profiling core is PicoDrive with our patch
(`tools/harness/build_trace_core.sh`); it agrees with BlastEm on late frames closely.

## Things to know

- The game does a frame's work inside its vertical blank interrupt (`000BB2`). `F704` says
  whether the last frame finished, and `A280` counts finished frames. A late frame is a video
  frame in which `A280` didn't go up.
- The Bash tool's shell is zsh: write `"${f}:path"`, not `"$f:path"`. `awk` is mawk.
- Don't name a file in `tools/` after a Python standard library module (`dis.py` broke
  capstone's import).
- `capstone` and `PIL` are installed for Python.
- The patch's assembly is GNU as with Motorola-style operands: `|` starts a comment, hex is
  `0x`, and RAM addresses are written in full (`(0xffffa920).w`). Code that replaces the
  game's own starts with the `replace` macro (`patch/defs.inc`); everything else lands
  after the original megabyte, at `100000`.
- The game's loader (graphics and map data, `002506`) works in whatever time a frame leaves
  over, and stage scripts wait for it, so the frame of game a load ends on depends on
  timing. `same.py` holds the game still while the loader is working, in both runs, so
  that doesn't show as a difference (`--free` turns that off).
- A player can hold two weapons, and each pair's shots have a handler of their own.
  `--weapon flame+chaser` on `bot.py`, `load.py`, `same.py` and `work.py` gives both
  players that pair (`docs/notes/weapons.md`). Flame and flame is the heaviest setup.
- `same.py` can end with "same game, as far as frame N": a load fell out of step between
  the two runs, which is the game's timing and not a difference (its notes explain).
  `prove.py` plays such a run again with other buttons.
- `tools/build_rom.py` leaves out the pieces in its `HELD` list unless `--only` names them
  (it's empty now).
- One bug in the game is fixed, by Chris's decision: `patch/sample_end.s` (the Z80's
  unguarded write when a sample ends). `patch/sound.s` depends on it. The Z80's program is
  loaded once, at power-on, so the fix isn't in effect in a run started from a state saved
  with the original ROM; `soundtest.py` starts each ROM from power-on for that reason.
- In the patch's assembly, don't write `||` in a `.if`: `|` starts a comment.
- `replace` takes the address as six hex digits and the length in decimal (`replace 055640, 56`).
  `tools/asm.py` stops if it can't read one.
- From power-on the patched ROM reaches every screen 13 video frames after the original:
  the game checksums the whole ROM at start-up (`000356`), and the ROM is an eighth
  bigger. Compare the two from power-on with that shift.
- `Game.sound()` and `Game.section()` hang if called in the first frames after power-on
  (BlastEm can't save its state yet). Run 120 frames first.
- `tools/build_rom.py` keeps its working files in `build/patch/` even with `-o`, so two
  builds at once can mix their pieces. One build at a time, or point `asm.OUT` somewhere
  else first (`scratch/mine/build_head.py` does).
- On the profiling core a video frame ends while the game is at work, so the game's rest
  can't be seen there (`same.py` and the loader hold need BlastEm), and saving the
  machine's state shifts its timing slightly: a run with saves in it isn't the run
  without them.
- Late frames that no patch changes are usually loads (the loader has a job, `F720`) or
  the game's own delay loops (`docs/notes/stages.md`). `fights.py` counts loads apart.
- BlastEm's libretro core ignores cheat codes (its `retro_cheat_set` is empty). PicoDrive
  and Genesis Plus GX take Pro Action Replay codes such as `FFA424:03E7`.
