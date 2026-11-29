| A bug fix, not an optimization: the Z80 guards the write that ends a sample.
| (Chris decided on 2026-11-21 that this bug is to be fixed. docs/bugs.md, "A sample
| ending can put 0 in an FM register".)
|
| A write to the YM2612 is two writes: the register's number, then its value. The Z80
| plays the samples and the 68000 everything else, and the 68000 stops the Z80 whenever
| it wants the chip. So that it never stops the Z80 between the two halves of a write,
| the Z80 sets a flag (1FFD in its RAM) around each of its writes, and the 68000 lets the
| Z80 run on and tries again if it finds the flag set (06639E).
|
| The Z80 leaves the flag out in one place: at 0156 in its program, where a sample that
| has played out switches the sample channel off (register 2B = 0). Stopped between the
| halves there, the Z80's 0 lands in whichever register the 68000 wrote last, usually a
| channel's frequency, and a note goes flat.
|
| The Z80's program has no room to spare, so the guarded write goes in the Z80's RAM just
| past the program, at 1F28, and the program's own write at 0156 becomes a jump to it. The
| Z80 uses nothing between the end of its program and its stack at 1FF0. Both are put
| there when the driver has copied the program to the Z80 (06627C), before the Z80 is
| started; the copy of the program in the ROM is left as it is.
|
| The sample channel is switched off exactly as before, a few Z80 instructions later.

	.include "defs.inc"

.equ	Z80_RAM,	0xa00000
.equ	FAULT,		0x0156		| in the Z80's program: the unguarded write, 8 bytes
.equ	AFTER,		0x015e		| what follows it
.equ	SPARE,		0x1f28		| the first byte after the program

	replace 0662a2, 6		| lea $a01ff8.l,a0: the program has just been copied
	jmp	sample_end

	.text
sample_end:
	lea	(Z80_RAM+FAULT).l,a0
	move.b	#0xc3,(a0)+		| jp SPARE
	move.b	#SPARE & 0xff,(a0)+
	move.b	#SPARE >> 8,(a0)+
	lea	(guarded,pc),a0
	lea	(Z80_RAM+SPARE).l,a1
	moveq	#guarded_end-guarded-1,d0
1:	move.b	(a0)+,(a1)+
	dbra	d0,1b			| d0 is left at -1, as the game's copy loop left it
	lea	(Z80_RAM+SPARE).l,a1	| and a1 where that loop left it
	lea	(Z80_RAM+0x1ff8).l,a0	| the instruction this took the place of
	jmp	(0x662a8).l

| Z80 code, for 1F28.
guarded:
	.byte	0x3e,0x80		| ld a,80
	.byte	0x32,0xfd,0x1f		| ld (1ffd),a		a write is under way
	.byte	0x21,0x00,0x40		| ld hl,4000
	.byte	0x36,0x2b		| ld (hl),2b		register 2B
	.byte	0x23			| inc hl
	.byte	0x36,0x00		| ld (hl),00		the sample channel off
	.byte	0xaf			| xor a
	.byte	0x32,0xfd,0x1f		| ld (1ffd),a		done
	.byte	0xc3,AFTER & 0xff,AFTER >> 8	| jp AFTER, which loads a and hl afresh
guarded_end:
	.even
