# Subsystem notes

One file for each part of the game, written while reading the disassembly with the profiles
beside it. `docs/how-the-game-works.md` is the overview and uses the same names.

Each file is laid out the same way:

1. **Summary**: what this part of the game does, in a paragraph.
2. **Routines**: address, what it does, how often it runs in a frame, and its cost.
3. **Data**: the RAM it uses and the formats of the ROM data it reads.
4. **A frame, step by step**: how the routines fit together.
5. **Where the time goes**: figures from the profiles, saying which profile.
6. **What could be made faster**: each idea with where it is, what it would save and how
   that was worked out, what could go wrong, and how to show the game behaves the same.
7. **Possible bugs and oddities**: where, what happens, how sure we are, how to see it.
8. **Open questions**.

Addresses are 68000 addresses in hex; RAM is written without the leading `FF`. The notes
describe the game's code in words. They don't reproduce it.
