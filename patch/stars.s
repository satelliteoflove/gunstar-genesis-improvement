| The space shooter's star field, eight lines at a time.
|
| The streaming stars are plane B scrolled sideways by a different amount on every line.
| Each frame, for each of 200 lines, the game adds the line's speed to its position (both
| 32 bits, at FFAE60 and FFAA60) and puts the whole-pixel part of the position in the
| line's entry of the scroll table. It did that one line at a time through one register,
| at 68 cycles a line: 13,650 cycles in every frame of the stage.
|
| This does the same sums eight lines at a time: eight positions are loaded with one
| instruction, the eight speeds added, the eight results stored with one instruction, and
| the eight table entries written. It comes to 49 cycles a line. Every position and every
| table entry gets the same value as before. The registers and flags are left exactly as
| the game's loop left them, though nothing is known to look at them.

	.include "defs.inc"

.equ	POSITIONS,	0xffffaa60
.equ	SPEEDS,		0xffffae60
.equ	TABLE,		0xffffe462	| plane B's word of the scroll table's 25th line
.equ	LINES,		200

	replace 0081ae, 8		| the loop's first two instructions; the rest is left unused
	jmp	stars

	.text
stars:	movem.l	d0/d2-d7,-(sp)
	lea	(POSITIONS).w,a1
	lea	(SPEEDS).w,a2
	lea	(TABLE).w,a3
	.set	entry, 0
	.rept	LINES/8
	movem.l	(a1)+,d0-d7
	add.l	(a2)+,d0
	add.l	(a2)+,d1
	add.l	(a2)+,d2
	add.l	(a2)+,d3
	add.l	(a2)+,d4
	add.l	(a2)+,d5
	add.l	(a2)+,d6
	add.l	(a2)+,d7
	movem.l	d0-d7,-32(a1)
	swap	d0
	move.w	d0,entry(a3)
	swap	d1
	move.w	d1,entry+4(a3)
	swap	d2
	move.w	d2,entry+8(a3)
	swap	d3
	move.w	d3,entry+12(a3)
	swap	d4
	move.w	d4,entry+16(a3)
	swap	d5
	move.w	d5,entry+20(a3)
	swap	d6
	move.w	d6,entry+24(a3)
	swap	d7
	move.w	d7,entry+28(a3)
	.set	entry, entry+32
	.endr
| What the game's loop left behind: the last line's value in d1, d0's low word at -1, a3
| past the last entry, and the flags of the last entry written.
	lea	LINES*4(a3),a3
	move.l	d7,d1
	movem.l	(sp)+,d0/d2-d7
	move.w	#-1,d0
	tst.w	d1
	rts
