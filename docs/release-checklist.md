# What's left before v1.1

Written 2026-11-28 for v1.0, after Chris played the patched game through, and brought up
to date on 2026-11-29 for v1.1. Version 1.0 (thirteen optimizations and one bug fix) was
never put on RHDN; 1.1 adds nine more optimizations and is the first release. `TODO.md`
remains the working list; this sorts what the release still needs, in the form the
Immortal patch's checklist took.

## Where things stand

On `main` since 2026-11-29: twenty-two optimizations and one bug fix, all in the default
build. `docs/optimizations.md` has each one and the measurements.

Checked by script, on the 1.1 build: the whole-game test (330 runs of a minute, 1.1
million frames of game, all the same game as the original), the sound test (every song
and effect, and 80 medleys), 54 fights played properly by the pilot (`docs/fights.md`),
and the intro from power-on on BlastEm, PicoDrive and Genesis Plus GX.

Chris played the whole game through on 2026-11-28 in RetroArch on BlastEm's core, one
player, with a vitality cheat, and noticed no slowdown anywhere, the space shooter
included. That was version 1.0. **Nobody has played 1.1 by hand**: its nine further
changes rest on the scripts. The ninth (the boss rush's sphere chain) came from Chris
watching the reel of the build with the first eight, and the build was made again with
it. One player is much lighter than two: across the whole game the original has 0.6% of
its frames late with one flame player and 6.7% with two
(`docs/data/frame-times-*.json`).

## Should hold up the release

1. **A play-through by hand of 1.1.** Version 1.0 was played through (above). The release
   texts say which version was played; if Chris plays 1.1, change them to say so. Nobody
   has played either by hand with two players.
2. **Patchers.** Flips (built from its source, commit ff216a7, `~/.local/bin/flips`)
   applies the 1.1 BPS to the original and gives the tested ROM byte for byte (CRC32
   127AF503), and it refuses a ROM that isn't the original. Checked 2026-11-29. Rom
   Patcher JS (commit 4f17297) does the same through its library, the code its web page
   runs, with the ROM check on (2026-12-25). Its command-line wrapper's `-v` never
   reaches the library, so the command line patches any ROM without checking.
3. **Release notes and package.**
   - the readme: `docs/release/readme.txt`, with the 1.1 build's figures and hashes. If
     the ROM changes, update them;
   - the BPS: `tools/make_bps.py` writes
     `build/Gunstar-Heroes-Genesis-Improvement-v1.1.bps`, the name the readme gives;
   - the RHDN texts: `docs/release/rhdn.md`, drafts for Chris to edit;
   - screenshots for the page: taken 2026-11-29 from the 1.0 build, twelve of them in
     `scratch/rhdn/`, listed in `docs/release/rhdn.md`. The 1.1 build shows the same
     pictures at the same frames of game;
   - the video: `tools/harness/reel.py` writes `scratch/video/gunstar-reel.mp4`, about two and a
     half minutes: a title card, six fights on the original and on 1.1 side by side, and an
     end card. The cards' wording is a draft for Chris to edit (it's at the top of the script);
   - the release date in the readme: not set.
4. **`README.md`.** Its figures and chart are the 1.1 build's (2026-11-29). The whole-game
   and stage percentages, here and in the release texts, count every frame of game each ROM
   plays in its minute (0.18% late with the patch, and 0.3% in the space shooter stage);
   an earlier count of only the frames both ROMs reached gave 0.15% and 0.1%.
5. **Merge into `main`.** Done 2026-11-29 at Chris's word, for 1.0 and again for 1.1.

## Chris's decisions

- **The ROM's size.** It grew by 128 KB for 24 KB of code. Trimming it to 24 KB would cut
  the extra fifth of a second at start-up (the game checksums the whole ROM) to almost
  nothing, and would mean running the whole-game test again. Recommended: leave it.
- **The other bugs in `docs/bugs.md`.** One is fixed (the sample-end sound bug). The rest
  are written up and untouched.
- **Whether the repository goes public at release**, as the Immortal's did.
- **A version mark in the game.** The Immortal's release went without one.

## Worth doing first, if time allows

- **50 Hz.** Never tried. The readme says so.
- **Genesis Plus GX and PicoDrive.** The intro from power-on, and on Genesis Plus GX two
  one-minute runs by script of the 1.0 build (the airship and the space shooter; late
  frames in line with BlastEm), plus whatever Chris played on.
- **The other seven weapon pairs in the whole-game test.** Three pairs are in it. The rest
  were measured in three scenes each but not proven section by section. Their shot
  handlers aren't changed by the patch.

## Can wait for a later version

- Real hardware and flash cartridges.
- The short bursts of late frames left with two players when something big blows up.
  Chris's view is that they're a nice effect there and don't need fixing.
- `work.py` failing to start lightning and lightning at the space shooter's boss.
