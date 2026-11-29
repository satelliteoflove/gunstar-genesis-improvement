| The ground test, written straight through.
|
| Players, soldiers and other things on foot ask what kind of ground is at a point on the
| screen: about ten times a frame for two players, and nineteen in the Empire's base with
| its soldiers. Each asking went through three routines. A filter (00BA4C and four like
| it, one for each sort of question: floor, wall, ceiling) called a wrapper (00B94A), which
| saved three registers, called the lookup itself (00B95A) and restored them: 106 cycles
| of saving, calling and returning around a lookup of 175.
|
| Here each filter holds the lookup. It works in D2, which the answer goes in anyway, and
| in D0 and A0, of which it saves only what it changes: D0's low word and A0. D1 isn't
| touched. A lookup with its filter costs about 90 cycles less. The wrapper's other
| callers get the same lookup without the filter.
|
| What comes back is the same: the answer in D2's low word, D0, D1 and A0 as they were,
| and the flags as the game's code left them (the filters' own tests set them, and where
| a filter returns on the lookup's flags, a test of the answer gives the same ones; the
| extend flag is clear after either). 00B95A itself is still there for the routines that
| call it directly.

	.include "defs.inc"

.equ	SCROLL_X,	0xffffa954
.equ	SCROLL_Y,	0xffffa956
.equ	BLOCKS,		0xffff0000	| the block map, 64 words a row
.equ	CLASSES,	0xffff7800	| a class for each block
.equ	FLIPPED,	0xb9a2		| the class a flipped block counts as

| The lookup: the class of the ground at D0 across and D1 down, in D2's low word.
| With `flags`, the flags are left as a test of the answer.
.macro lookup flags=1
	move.l	a0,-(sp)
	move.w	d0,-(sp)
	move.w	d1,d2
	add.w	(SCROLL_Y).w,d2
	lsl.w	#4,d2
	andi.w	#0x1f80,d2
	add.w	(SCROLL_X).w,d0
	lsr.w	#2,d0
	andi.w	#0x7e,d0
	add.w	d2,d0
	lea	(BLOCKS).l,a0
	move.w	(a0,d0.w),d0		| the block: its number, and whether it's flipped
	move.w	d0,d2
	andi.w	#0x7ff,d2
	lea	(CLASSES).l,a0
	adda.w	d2,a0
	clr.w	d2
	move.b	(a0),d2
	beq.s	1f
	lsr.w	#6,d0			| a class other than 0 depends on the block's flips
	and.w	d2,d0
	andi.w	#0x60,d0
	lsr.w	#2,d0
	eor.w	d0,d2
	lea	(FLIPPED).l,a0
	move.b	(a0,d2.w),d2
1:	move.w	(sp)+,d0
	movea.l	(sp)+,a0
	.if	\flags
	tst.b	d2
	.endif
.endm

	replace 00b94a, 8		| the wrapper's movem and its call
	jmp	wrapped

	replace 00ba4c, 8		| each filter's call of the wrapper and what follows
	jmp	floor
	replace 00ba74, 8
	jmp	from_20_to_37
	replace 00baa4, 8
	jmp	from_28_to_2f
	replace 00bafc, 8
	jmp	solid
	replace 00bb34, 8
	jmp	solid_or_nothing

	.text
wrapped:
	lookup
	rts

| 1 to 1F count as nothing.
floor:	lookup
	beq.s	1f
	cmpi.w	#0x1f,d2
	bhi.s	1f
	clr.w	d2
1:	rts

| Only 20 to 37 count.
from_20_to_37:
	lookup	0
	cmpi.w	#0x20,d2
	bcs.s	1f
	cmpi.w	#0x38,d2
	bcs.s	2f
1:	clr.w	d2
2:	rts

| Only 28 to 2F count.
from_28_to_2f:
	lookup	0
	cmpi.w	#0x28,d2
	bcs.s	1f
	cmpi.w	#0x30,d2
	bcs.s	2f
1:	clr.w	d2
2:	rts

| Below 20 counts, unless bit 2 is set.
solid:	lookup
	beq.s	2f
	btst	#2,d2
	bne.s	1f
	cmpi.w	#0x20,d2
	bcs.s	2f
1:	clr.w	d2
2:	rts

| Below 20 counts if bit 2 is set.
solid_or_nothing:
	lookup	0
	btst	#2,d2
	beq.s	1f
	cmpi.w	#0x20,d2
	bcs.s	2f
1:	clr.w	d2
2:	rts
