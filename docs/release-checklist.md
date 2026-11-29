# What's left before v1.0

Written 2026-11-28, after Chris played the patched game through and called the slowdown
work done. `TODO.md` remains the working list; this sorts what a first release on RHDN
still needs, in the form the Immortal patch's checklist took.

## Where things stand

On `feature/analysis` (nothing is on `main` yet): thirteen optimizations and one bug fix,
all in the default build. `docs/optimizations.md` has each one and the measurements.

Checked by script: the whole-game test (330 runs of a minute, 1.1 million frames of game,
all the same game as the original), the sound test (every song and effect, and 80
medleys), and the intro from power-on. It runs from power-on on BlastEm, PicoDrive and
Genesis Plus GX.

Chris played the whole game through on 2026-11-28 in RetroArch with a vitality cheat, and
noticed no slowdown anywhere, the space shooter included.

## Should hold up the release

1. **A full play-through by hand.** Done 2026-11-28 (above). Which core it was on, and
   whether it was one player or two, isn't written down yet.
2. **Patchers.** Not done. The BPS has only been applied with our own code in
   `tools/make_bps.py`, which checks the patch's three checksums and gives back the patched
   ROM (CRC32 3C702FD4). Flips isn't installed here, and Rom Patcher JS has to be tried by
   hand.
3. **Release notes and package.**
   - the readme: drafted, `docs/release/readme.txt`. Its hashes are the current build's;
     if the ROM changes, update them;
   - the BPS's name: `Gunstar-Heroes-Genesis-Improvement-v1.0.bps` in the readme.
     `tools/make_bps.py` still writes `build/gunstar-heroes-improvement.bps`;
   - the RHDN texts: drafted, `docs/release/rhdn.md`, for Chris to edit;
   - screenshots for the page: not taken;
   - the release date in the readme: not set.
4. **`README.md`.** Brought up to date on 2026-11-22.
5. **Merge into `main`.** Everything is on `feature/analysis`. Chris's go-ahead needed.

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
