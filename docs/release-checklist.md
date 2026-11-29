# What's left before v1.0

Written 2026-11-28, after Chris played the patched game through and called the slowdown
work done. `TODO.md` remains the working list; this sorts what a first release on RHDN
still needs, in the form the Immortal patch's checklist took.

## Where things stand

On `main` since 2026-11-29: thirteen optimizations and one bug fix,
all in the default build. `docs/optimizations.md` has each one and the measurements.

Checked by script: the whole-game test (330 runs of a minute, 1.1 million frames of game,
all the same game as the original), the sound test (every song and effect, and 80
medleys), and the intro from power-on. It runs from power-on on BlastEm, PicoDrive and
Genesis Plus GX.

Chris played the whole game through on 2026-11-28 in RetroArch on BlastEm's core, one
player, with a vitality cheat, and noticed no slowdown anywhere, the space shooter
included. One player is much lighter than two: across the whole game the original has
0.6% of its frames late with one flame player and 6.7% with two
(`docs/data/frame-times-*.json`). So the play-through shows the patched game works from
start to finish, and the two-player figures rest on the scripts.

## Should hold up the release

1. **A full play-through by hand.** Done 2026-11-28 (above), one player on BlastEm. Nobody
   has played it by hand with two players.
2. **Patchers.** Flips done 2026-11-29: built from its source (commit ff216a7) and installed
   as `~/.local/bin/flips`. It applies the BPS to the original and gives the tested ROM
   byte for byte (CRC32 3C702FD4), and it refuses a ROM that isn't the original. Rom
   Patcher JS still has to be tried by hand in a browser.
3. **Release notes and package.**
   - the readme: drafted, `docs/release/readme.txt`. Its hashes are the current build's;
     if the ROM changes, update them;
   - the BPS's name: `Gunstar-Heroes-Genesis-Improvement-v1.0.bps` in the readme.
     `tools/make_bps.py` still writes `build/gunstar-heroes-improvement.bps`;
   - the RHDN texts: drafted, `docs/release/rhdn.md`, for Chris to edit;
   - screenshots for the page: taken 2026-11-29, twelve of them in `scratch/rhdn/`, listed
     in `docs/release/rhdn.md`;
   - the release date in the readme: not set.
4. **`README.md`.** Brought up to date on 2026-11-22; the chart of frame times added on
   2026-11-29.
5. **Merge into `main`.** Done 2026-11-29 at Chris's word.

## Chris's decisions

- **The ROM's size.** It grew by 128 KB for 17 KB of code. Trimming it to 16 KB would cut
  the extra fifth of a second at start-up (the game checksums the whole ROM) to almost
  nothing, and would mean running the whole-game test again. Recommended: leave it.
- **The other bugs in `docs/bugs.md`.** One is fixed (the sample-end sound bug). The rest
  are written up and untouched.
- **Whether the repository goes public at release**, as the Immortal's did.
- **A version mark in the game.** The Immortal's release went without one.

## Worth doing first, if time allows

- **50 Hz.** Never tried. The readme says so.
- **Genesis Plus GX.** Only two one-minute runs by script (the airship and the space
  shooter; late frames in line with BlastEm), plus whatever Chris played on.
- **The other seven weapon pairs in the whole-game test.** Three pairs are in it. The rest
  were measured in three scenes each but not proven section by section. Their shot
  handlers aren't changed by the patch.

## Can wait for a later version

- Real hardware and flash cartridges.
- The space shooter's boss with flame setups (400 to 626 late frames a minute). What's
  left there is many small cuts; see "Where things stand" in `docs/optimizations.md`.
- `work.py` failing to start lightning and lightning at the space shooter's boss.
