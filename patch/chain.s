| The space shooter's boss: its chain of pieces, a little shorter each.
|
| The boss at the end of the space shooter is built from two to three dozen objects of
| one kind, and each one's handler (027144) works out where it sits: an angle and a
| distance from the object it hangs off, through the sine tables and two multiplies.
| It's the costliest routine of that fight, about 16,000 cycles in a heavy frame.
|
| There isn't much to take out, since the multiplies and the table reads are the work.
| This is the same handler with three things trimmed in the part that chooses the
| piece's picture and flips: the object's attribute word was cleared of its flip bits in
| memory and then had them put back, where writing the finished word once does the same;
| a word was read from the object twice; and the branches are short ones. Every value
| written is the same, and so is each register on the way out.

	.include "defs.inc"

.equ	TURN,		0xffffc9d6	| added to every piece's angle
.equ	LEAN,		0xffffc9d4
.equ	REACH,		0xffffc9d0	| added to every piece's distance
.equ	SINES,		0x2977c
.equ	COSINES,	0x297fc

	replace 027144, 8		| its first two instructions
	jmp	chain

	.text
chain:	move.w	#0x1fe,d7
	move.w	0x56(a5),d0
	add.w	(TURN).w,d0
	and.w	d7,d0
	move.l	0x4c(a5),d1		| the piece's table of pictures, if it has one
	beq.s	4f
	movea.l	d1,a0
	move.w	0x50(a5),d3
	move.w	d0,d1
	add.w	d3,d1
	andi.w	#0x800,d3
	move.w	0xe(a5),d2
	and.w	d7,d1
	cmpi.w	#0x100,d1
	bmi.s	1f
	ori.w	#0x1800,d2
	bra.s	2f
1:	andi.w	#0xe7ff,d2
2:	cmpi.w	#0x100,(LEAN).w
	bmi.s	3f
	eori.w	#0x800,d2
3:	eor.w	d3,d2
	move.w	d2,0xe(a5)
	asr.w	#3,d1
	andi.w	#0x1c,d1
	move.l	(a0,d1.w),8(a5)
4:	movea.l	#SINES,a2
	movea.l	#COSINES,a3
	move.w	0x54(a5),d4
	cmp.w	0x52(a5),d4
	bpl.s	5f
	addq.w	#2,0x54(a5)
5:	add.w	(REACH).w,d4
	bpl.s	6f
	moveq	#0,d4
6:	move.w	d0,d1
	add.w	(LEAN).w,d1
	and.w	d7,d1
	move.w	(a2,d0.w),d0
	move.w	(a3,d1.w),d1
	muls.w	d4,d0
	muls.w	d4,d1
	asl.l	#2,d0
	asl.l	#2,d1
	movea.w	0x4a(a5),a0
	add.l	0x14(a0),d0
	move.l	d0,0x14(a5)
	add.l	0x10(a0),d1
	move.l	d1,0x10(a5)
	rts
