# TODO

What's been found so far is in `docs/how-the-game-works.md`.

## Understanding the game

- [x] Get it running under the test harness, with scripted input and screenshots.
- [x] Find how a frame is put together and how the game ends up late.
- [x] Measure late frames, and work per frame.
- [x] Profile by routine and by call tree.
- [x] Reproduce real slowdown: two players with flame on the airship climb loses 15 to 24
      frames a second.
- [ ] Read each subsystem and write it up in `docs/notes/`: sound driver, sprites and video
      updates, background and scrolling, players and their shots, objects and collisions.
- [ ] Identify the screens and object kinds that haven't been named.
- [ ] Get past the first bosses. The bot can't beat them, so stages 5 to 7 and most bosses
      haven't been measured at all. Either a better bot, or saved states from someone playing.
- [ ] Check the measurements on our BlastEm fork build as well as the libretro cores.

## Performance

- [ ] List the candidate optimizations with what each should save, in `docs/optimization-plan.md`.
- [ ] Decide how a change is proven not to alter the game (same inputs, same game state,
      frame by frame, against the original).

## Bugs

- [ ] Keep `docs/bugs.md` up to date as the code is read.
