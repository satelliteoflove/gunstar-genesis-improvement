# Release checklist

Written 2026-11-28 for v1.0 and brought up to date for v1.1. Version 1.0 (thirteen
optimizations and one bug fix) was never released. Version 1.1 adds nine more
optimizations and a version mark on the title screen, and it was the first release.
`TODO.md` is still the working list.

## Released

Version 1.1 came out on 2026-12-25 as a GitHub release:
https://github.com/satelliteoflove/gunstar-genesis-improvement/releases/tag/v1.1. It
holds the BPS (`Gunstar-Heroes-Genesis-Improvement-v1.1.bps`, 24,729 bytes) and the readme
(`Gunstar-Heroes-Genesis-Improvement-v1.1-readme.txt`). The BPS downloaded from the
release is the same file, byte for byte, as the one built locally. The patched ROM is
1,179,648 bytes, CRC32 D33AE531, SHA-1 B5D9AFA2AFAD267031ABABBAA9281FB229E64659. The
repository went public the same day.

The comparison video went up on YouTube on 2026-12-26: https://youtu.be/p10LTjgVOiA. It's
the reel from `tools/harness/reel.py` (six fights, the original and 1.1 side by side), and
the README, the RHDN texts and the GitHub release's notes link to it.

On RHDN, the Personal Projects forum post went up first, on 2026-12-26, with its
formatting redone by Chris in the forum's BBCode. The hack page was submitted and approved
the same day:
https://www.romhacking.net/hacks/10841/. The news post was submitted the same day and was
waiting for review. The texts as posted are in `docs/release/rhdn.md`; the copies in
the forum's BBCode, one line to a paragraph, are in `scratch/rhdn/`.

## What was checked

- **By script, on the 1.1 build without the version mark** (CRC32 127AF503):
  - the whole-game test: 330 runs of a minute each, 1.1 million frames of game, all
    the same game as the original;
  - the sound test: every song and effect, and 80 medleys;
  - 54 fights played properly by the pilot (`docs/fights.md`);
  - the intro from power-on on BlastEm, PicoDrive and Genesis Plus GX.
- **The version mark** (`patch/version.s`), against the build without it, from power-on:
  - RAM differs only in the title's sprite lists and in load timing, and the load
    timing comes back into step on its own;
  - both builds reach play on the same video frame;
  - 1,800 frames of two-player play in each of two stages are identical;
  - the ROMs differ only in the header's checksum, the 24 bytes at `01B8F0` and the new
    code at the end.
- **By hand:**
  - Version 1.0 was played through on 2026-11-28 in RetroArch on BlastEm's core, one
    player, with a vitality cheat. Chris noticed no slowdown anywhere.
  - On 1.1, the space shooter's boss and the boss rush were played with two players on
    one controller, with flame and flame and full vitality (2026-12-25). The states come
    from `tools/harness/handtest.py`. Both played correctly. The boss rush showed no
    slowdown. The shooter's boss still slows down briefly in its blue winged form. That
    was accepted, and the readme says so.
- **Patchers.**
  - Flips (built from source, commit ff216a7) applies the BPS and gives the tested ROM
    byte for byte. It refuses a ROM that isn't the original.
  - Rom Patcher JS (commit 4f17297) does the same through its library, which is the code
    its web page runs, with the ROM check on. Its command-line wrapper's `-v` never
    reaches the library, so the command line patches any ROM without checking.

## Chris's decisions

- **The ROM's size:** left as it is (2026-12-25).
- **The other bugs in `docs/bugs.md`:** one is fixed (the sample-end sound bug). The rest
  are written up and untouched.
- **The repository:** went public at release (2026-12-25). Its history was checked first:
  no ROM, build, state or screenshot was ever committed.
- **A version mark:** yes (2026-12-25). "IMPROVEMENT PATCH V1.1" appears under the
  title's copyright line.
- **Gunstar Heroes Plus** (XeroShinobi, 1.2, source at `Mike790/Gunstar-Heroes-Plus` on
  GitHub): not compatible, and the readme and RHDN texts say so. Both patches put their
  new code at `100000`, and its "MOD BY XEROSHINOBI" line is where the version mark is.
  In the original megabyte the two only meet in the header. Chris is getting in touch
  with its author. A combined build would need one patch's code moved and a decision on
  the title line.

## Still to do

- **The RHDN news post:** check that it was approved.

## For a later version

- A two-player hand-test state for the helicopter (2-7). The script's walk there failed
  twice.
- 50 Hz. Never tried, and the readme says so.
- Real hardware and flash cartridges.
- The other seven weapon pairs in the whole-game test. Three pairs are in it. The rest
  were measured in three scenes each but not proven section by section. The patch doesn't
  change their shot handlers.
- The shooter boss's blue winged form.
- The short bursts of late frames left with two players when something big blows up.
  Chris's view is that they're a nice effect there and don't need fixing.
- `work.py` failing to start lightning and lightning at the space shooter's boss.
