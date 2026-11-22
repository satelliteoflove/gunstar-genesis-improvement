# Bugs and oddities in the original game

Things noticed while reading the code or running the game. Nothing here has been fixed.
Each entry says what was seen, where, how sure we are, and what a fix would involve, so that
it can be decided on later.

## Oddities (not bugs)

### A CPU meter that can't be switched on

- **Where:** `0013A0`-`001414` draw it; `01F8EC` would toggle it.
- **What:** with bit 7 of `F746` set, the game changes the border color partway through the
  frame, which shows as a bar whose height is how much of the frame the game used. The
  routine that toggles the bit (pause, then a button) is never called: the play screen calls
  the `rts` just before it.
- **How sure:** read from the code. Not yet tried by poking `F746`.

## Possible bugs

None confirmed yet.
