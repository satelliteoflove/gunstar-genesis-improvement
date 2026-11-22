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
- [ ] The sound driver change (`patch/sound.s`) is written and tested but held out of the
      build until Chris decides about the sample-end bug (`docs/bugs.md`). It's the biggest
      thing left: with two flame players the last boss goes from 290 late frames a minute to
      34 with it (the table at the end of `docs/optimizations.md`). The other three weapons
      are nearly clear without it. Plan items 11 and
      14 (sound) aren't built.
- [x] Measure the boss fights in `docs/notes/stages.md` with the patch (the table in
      `docs/optimizations.md`). Two flame players still lose 200 to 600 frames a minute in
      them.
- [ ] Go after what's left in the fights. Profiles of the patched ROM are in
      `scratch/prof/patched/` (read them with `hot.py --symbols build/gunstar-final.sym`).
      At the shooter's boss a frame of game spends about 22,600 cycles on sprites, 21,200
      on objects (11,500 of it the boss's kind `028`, `027144`), 17,200 on sound, 12,000
      on shots, 10,400 on the stars, 8,900 on collisions and 7,900 on the players. Sound is
      the largest piece nothing has been done about. Also the boss rush room's kind `41C`.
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
