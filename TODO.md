# TODO

What's been found so far is in `docs/how-the-game-works.md`.

## Understanding the game

- [x] Get it running under the test harness, with scripted input and screenshots.
- [x] Find how a frame is put together and how the game ends up late.
- [x] Measure late frames, and work per frame.
- [x] Profile by routine and by call tree.
- [x] Reproduce real slowdown: two players with flame on the airship climb loses 15 to 24
      frames a second.
- [x] Read each subsystem and write it up in `docs/notes/`: sound driver, sprites and video
      updates, background and collisions, players and their shots, objects.
- [x] Read the space shooter's own code and what the background routine does on that stage
      (`docs/notes/shooter.md`).
- [ ] Check the notes' main claims by hand before building on them. They were written by
      separate readers; the figures were taken from the profiles but the estimates of savings
      haven't been tested.
- [ ] Identify the screens and object kinds that haven't been named.
- [x] Reach stages 5 to 7 (by setting the stage variable on the loading screen). The space
      shooter, stage 6, is the worst so far: 30 frames late in a second.
- [x] Get past the bosses: `tools/harness/sections.py` starts any of 66 sections, and
      `docs/notes/stages.md` has the survey of all of them.
- [ ] Check the measurements on our BlastEm fork build as well as the libretro cores.

## Performance

- [x] List the candidate optimizations with what each should save, in `docs/optimization-plan.md`:
      about 21,000 cycles a frame (16%) on paper.
- [ ] Build them, measuring each with `work.py` and proving each with `same.py` and
      `prove.py`. Built so far (`docs/optimizations.md`): the background, the space shooter's
      stars and scroll fill, the object pool walk, the sprite layers, the sprite writer's
      loops, the flame handler, Pinky Roader's tables, the collision lists, the shots'
      walk, the loop that moves objects. Left from the plan: the flame trail (10), the ground test wrapper (12), the
      flicker phase (13), tile DMA commands (15), the smaller ones (16), and the other shot
      handlers (force `018C58`, lightning `018DB4`, chaser `01916C`) done as the flame's was.
- [x] The sound driver change (`patch/sound.s`) is in, with the game's sample-end bug
      fixed (`patch/sample_end.s`; Chris decided on 2026-11-21 to fix it). Plan items 11
      and 14 (sound) aren't built. Plan items 11 and
      14 (sound) aren't built.
- [x] Measure the boss fights in `docs/notes/stages.md` with the patch (the table in
      `docs/optimizations.md`). Two flame players still lose 200 to 600 frames a minute in
      them.
- [x] Go after the space shooter's boss (2026-11-22): the chain pieces, the handlers of the
      three heavy weapon pairs (flame and flame, chaser and flame, lightning and chaser), and
      instrument reloads and stereo writes in the sound driver. It went from 444 late frames
      a minute to 400 with two flame players; the pairs gained more.
- [ ] What's left is in "Where things stand" in `docs/optimizations.md`: the shooter's boss
      with flame setups (400 to 626 late frames a minute) and with lightning and chaser
      (220), and flame and flame at the last boss (197). Nothing stands out in the profiles
      (`scratch/prof/patched/`, read with `hot.py --symbols build/gunstar-patched.sym`), so
      it would be many small cuts: the players' sprite pieces (`002010`, the way `001F50`
      was done), the multi-piece sprite writer joined to the object loop, the collision
      pair loops' long branches, the sound driver's write routines.
- [x] Every fight played properly by the pilot and measured on three ROMs
      (`docs/fights.md`, 2026-11-29), and changes 14 to 20 from a profile of the patched
      shooter boss fight: the sprite loop, the players' pieces, the tile commands, the
      status bars, the flame's animation and firing step, three small ones, and the sound
      driver's track frames. Proven together (`prove.py`, `soundtest.py`). Not merged into
      `main`, and the release files (the BPS, the release texts' figures, the README's
      chart) still describe the build after change 13.
- [x] Change 21, the ground test (`patch/ground.s`), proven with the rest (`prove.py`,
      2026-11-29). The optimization work stops here: the bursts left when something big
      blows up are fine as they are (Chris).
- [x] Change 22, the boss rush's core (`patch/core_boss.s`, 2026-11-29): Chris saw the
      sphere attack drop into the 30s of frames a second in the reel and asked for a look.
      Proven with the rest and rolled into 1.1, whose files were all made again.
- [x] The showcase reel (`tools/harness/reel.py`, `scratch/video/gunstar-reel.mp4`).
- [x] The space shooter's boss with its wings spread (the reel, about 1:25): profiled and
      left as it is (2026-11-29, Chris agreed). The boss doubles to 29 objects there, the
      time is spread across code already worked on, and what could still come out is less
      than the late frames are over by. `docs/optimizations.md`, "looked at and left".
- [x] Version 1.1 (2026-11-29): the BPS (`tools/make_bps.py` writes
      `build/Gunstar-Heroes-Genesis-Improvement-v1.1.bps`), the readme, the RHDN drafts,
      the README and its chart, and `docs/fights.md` all carry the final build's figures,
      and everything is merged into `main`. What the release still needs is in
      `docs/release-checklist.md`; the first thing on it is that nobody has played 1.1
      by hand.
- [ ] Not planned, left from that profile: the sound driver's note frequency by table (needs a table
      built from the ROM, about 120 cycles), and the three ideas set aside in
      `docs/optimizations.md` because they aren't exact. The pilot can't see Timeron's
      vitality, and stops after a win where a stage wants something more of the players.
- [ ] Other pairs' shot handlers haven't been touched (force and force `018D1E`, chaser
      and chaser `018EAC`, force and chaser `018F5A`, force and lightning `0195B0`,
      lightning and flame `0194A4`, lightning and lightning `019516`, force and flame
      `01997C`). None of those setups is slow any more outside the shooter's boss.
- [ ] `work.py --stage 5 --section 7 --weapon lightning+lightning` fails to start ("the
      game never came to rest") from the saved lightning state. Not looked into.
- [ ] Make the single BPS patch for release with `tools/make_bps.py`, and check it with a
      patcher that isn't ours.
- [x] Move the sound test into `tools/` (`tools/harness/soundtest.py`).
- [x] Decide how a change is proven not to alter the game: `tools/harness/same.py` (same
      saved state, same buttons for the same frame of game, same memory after every frame).
      The sound driver's state is left out of it, so changes there need their own test:
      the stream of writes to the sound chips, compared before and after.
- [x] Write that sound test.
- [x] The ROM may grow past 1 MB (Chris, 2026-11-21).

## Bugs

- [ ] Keep `docs/bugs.md` up to date as the code is read.
