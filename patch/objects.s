| The walks of the object pool and of the shots, written out once for each record.
|
| Every frame the game goes through the 64 object records at FFC800-FFDFFF (01AC62) and
| calls the handler of each one that's in use. Most are empty most of the time, and the
| loop spent 46 cycles finding that out for each: load the record's first word, a long
| branch, step the pointer, test for the end, branch back.
|
| Here the loop is written out 64 times with each record's address built in, so an empty
| record costs 22 cycles: load its first word, and a short branch to the next. A record in
| use gets exactly what the loop did for it, in the same order: its handler is called with
| A5 pointing at it, two of its bytes are cleared, it's put on the list at (F758) unless
| it's marked to be removed, and it's removed (01ADB0) if marked or if it has gone far
| enough off the screen. D0 and A0 hold what they held in the loop at every point, and A5
| and the flags are left as the loop left them.
|
| The players' shots have 22 records of their own at FFBFC0-FFC7FF, walked by a loop
| that does exactly the same (018BEE), and it's written out the same way.

	.include "defs.inc"

.equ	POOL,		0xffffc800
.equ	SHOTS,		0xffffbfc0	| the 22 shot records, walked the same way (018BEE)
.equ	RECORD,		0x60
.equ	HANDLERS,	0x54c		| the table of handlers, by a record's first word
.equ	LIST_END,	0xfffff758	| where the next entry of this frame's list goes
.equ	REMOVE,		0x1adb0

| The walk of `count` records from `first`.
.macro walk first, count
	.set	record, \first
	.rept	\count
	move.w	(record).w,d0
	beq.s	3f
	lea	(record).w,a5
	movea.w	d0,a0
	movea.l	HANDLERS(a0),a0
	jsr	(a0)
	clr.b	0x22(a5)
	clr.b	0x47(a5)
	btst	#4,2(a5)		| marked to be removed
	bne.s	2f
	movea.w	(LIST_END).w,a0
	move.w	a5,(a0)+
	move.w	a0,(LIST_END).w
	btst	#1,2(a5)		| removed when it leaves the screen
	beq.s	3f
	move.w	0x10(a5),d0
	subi.w	#0x70,d0
	cmpi.w	#0x160,d0
	bhi.s	2f
	move.w	0x14(a5),d0
	subi.w	#0x40,d0
	cmpi.w	#0x130,d0
	bls.s	3f
2:	jsr	(REMOVE).l
3:
	.set	record, record + RECORD
	.endr
.endm

	replace 01ac62, 6		| lea $c800.w,a5 and the loop's first instruction
	jmp	objects

	replace 018bee, 6		| the same two instructions of the shots' walk
	jmp	shots

	.text
objects:
	walk	POOL, 64
	lea	(POOL + RECORD * 64).w,a5
	cmpa.w	#0xe000,a5
	rts

shots:	walk	SHOTS, 22
	lea	(SHOTS + RECORD * 22).w,a5
	cmpa.w	#0xc800,a5
	rts
