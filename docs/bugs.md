# Bugs and oddities in the original game

Things noticed while reading the code or running the game. Nothing here has been fixed.
Each entry says what was seen, where, how sure we are, and what a fix would involve, so that
it can be decided on later.

## Oddities (not bugs)

### A CPU meter that can't be switched on

- **Where:** `0013A0`-`001414` draw it; `01F8EC` would toggle it.
- **What:** with bit 7 of `F746` set, the game flicks the backdrop color through its 16
  values on the scanline where the frame's work ends. It shows as a short streak of colors,
  and how far down the screen it sits is how much of the frame the game used. The routine
  that toggles the bit (pause, then a button) is never called: the play screen calls the
  `rts` just before it.
- **How sure:** read from the code, and confirmed by setting `F746` to `$80` in a running
  game: the streak appears.

## Possible bugs

None confirmed yet.
