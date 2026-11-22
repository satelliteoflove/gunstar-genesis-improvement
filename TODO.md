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
- [ ] Read the space shooter's own code (`00391C`, 14,000 cycles a frame there) and what the
      background routine does on that stage (12,900).
- [ ] Check the notes' main claims by hand before building on them. They were written by
      separate readers; the figures were taken from the profiles but the estimates of savings
      haven't been tested.
- [ ] Identify the screens and object kinds that haven't been named.
- [x] Reach stages 5 to 7 (by setting the stage variable on the loading screen). The space
      shooter, stage 6, is the worst so far: 30 frames late in a second.
- [ ] Get past the bosses. The bot can't beat them, so only the opening stretch of each stage
      has been measured, and almost no boss. Either find the section variable's use and jump
      to sections, make the bot's shots kill, or use saved states from someone playing.
- [ ] Check the measurements on our BlastEm fork build as well as the libretro cores.

## Performance

- [x] List the candidate optimizations with what each should save, in `docs/optimization-plan.md`:
      about 21,000 cycles a frame (16%) on paper.
- [ ] Build them in the plan's order, measuring each with `work.py` and proving each with `same.py`.
- [ ] Move the sound test from `scratch/sound/` into `tools/`.
- [x] Decide how a change is proven not to alter the game: `tools/harness/same.py` (same
      saved state, same buttons for the same frame of game, same memory after every frame).
      The sound driver's state is left out of it, so changes there need their own test:
      the stream of writes to the sound chips, compared before and after.
- [ ] Write that sound test.
- [ ] The ROM has only about 2.5 KB unused. Decide with Chris whether the patch may grow it
      past 1 MB if the optimized code doesn't fit in place.

## Bugs

- [ ] Keep `docs/bugs.md` up to date as the code is read.
