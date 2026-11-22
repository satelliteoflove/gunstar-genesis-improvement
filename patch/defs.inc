| Shared by every file of the patch.

| Start code that takes the place of `length` bytes of the game at `address` (six hex
| digits, no prefix). tools/asm.py puts it there and fills what's left with nops.
.macro replace address, length
	.section .at_\address\()_\length,"ax"
.endm

| RAM the game never uses, which the patch keeps its own variables in. The game clears
| FFFF00-FFFFFF when it's switched on and keeps its settings in the first part of it;
| nothing reads or writes from FFFF30 up. FFFF30-FFFF33 is taken by the frame-time meter
| that tools/build_rom.py --meter adds.
.equ	PATCH_RAM, 0xffffff40
