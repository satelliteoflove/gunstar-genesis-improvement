| The collision lists, sorted with a jump instead of eight tests.
|
| Before anything is tested against anything, the game goes through this frame's objects
| (00B250) and puts each on up to eight lists by the eight bits of its role byte, then
| works out the edges of its two boxes from its position. For every object it tested
| each role bit in turn, and tested the object's two flip bits in memory once for each
| axis of each box: about 300 cycles for an ordinary object with one role, thirty-odd
| objects a frame.
|
| Here the role bits pick a short piece of code that writes just the lists needed, by one
| jump through a table, and the flip bits are looked at once for each box: an object that
| isn't flipped, as most aren't, runs straight through, and so does each of the three
| ways of being flipped (the boss of the space shooter has eight flipped pieces a frame).
| An object with no roles at all is passed by with one short branch. Every list gets the same entries in the same order and every box the
| same edges.
|
| The two players and the object at FFA800 still go through the game's routine (three
| calls a frame at 00B1D6).
|
| The lists' pointers: D4 A0 A1 A2 A3 D5 D6 D7, for role bits 7 6 5 4 3 2 1 0. The odd
| bits are roles for the first box (edges at 30-36 of the record), the even bits for the
| second (38-3E). D2 and D3 are the object's position, D1's upper half the loop's count.

	.include "defs.inc"

	replace 00b1f2, 8		| bsr $b250, and the instruction after it
	jmp	lists

| Put the object on the list a data register points to.
.macro via register
	exg	\register,a0
	move.w	a5,(a0)+
	exg	\register,a0
.endm

| Two edges of a box: offsets `first` and `second` of the record, added to the position
| in `position`, go to `to` and the word after it.
.macro edges first, second, position, to, work
	move.b	\first(a5),\work
	ext.w	\work
	add.w	\position,\work
	move.w	\work,\to(a5)
	move.b	\second(a5),\work
	ext.w	\work
	add.w	\position,\work
	move.w	\work,\to+2(a5)
.endm

| The same for a flipped object: the offsets change places and signs.
.macro flipped_edges first, second, position, to, work
	move.b	\second(a5),\work
	ext.w	\work
	neg.w	\work
	add.w	\position,\work
	move.w	\work,\to(a5)
	move.b	\first(a5),\work
	ext.w	\work
	neg.w	\work
	add.w	\position,\work
	move.w	\work,\to+2(a5)
.endm

	.text
lists:	move.w	(0xfffff75a).w,d1	| how many objects this frame
	beq.w	done
	subq.w	#1,d1
	lea	(0xffffed00).w,a4
next:	movea.w	(a4)+,a5
	move.b	0x21(a5),d0		| its roles
	bne.s	1f
	dbra	d1,next			| none: it's in no list
	bra.w	done
1:	clr.b	0x22(a5)
	swap	d1
	move.b	d0,d1
	move.w	0x10(a5),d2
	move.w	0x14(a5),d3

| ---- the first box's roles: bits 7, 5, 3, 1 ----
	andi.b	#0xaa,d0
	beq.w	second_box
	andi.w	#0xaa,d0
	move.w	first_table(pc,d0.w),d0
	jmp	first_table(pc,d0.w)
first_table:
	.irp	b7, 0, 1
	.irp	b5, 0, 1
	.irp	b3, 0, 1
	.irp	b1, 0, 1
	.org	first_table + \b7 * 0x80 + \b5 * 0x20 + \b3 * 8 + \b1 * 2
	.word	first_\b7\b5\b3\b1 - first_table
	.endr
	.endr
	.endr
	.endr

	.irp	b7, 0, 1
	.irp	b5, 0, 1
	.irp	b3, 0, 1
	.irp	b1, 0, 1
first_\b7\b5\b3\b1:
	.if	\b7
	via	d4
	.endif
	.if	\b5
	move.w	a5,(a1)+
	.endif
	.if	\b3
	move.w	a5,(a3)+
	.endif
	.if	\b1
	via	d6
	.endif
	.if	(\b7 + \b5 + \b3 + \b1) < 4
	bra.w	first_edges
	.endif
	.endr
	.endr
	.endr
	.endr

first_edges:
	move.b	0xe(a5),d0
	andi.b	#0x18,d0
	bne.s	first_flipped
	edges	0x2a, 0x2b, d2, 0x34, d0
	edges	0x28, 0x29, d3, 0x30, d0
	bra.w	second_box
first_flipped:				| D0 is 8 (flipped across), 16 (down) or 24
	cmpi.b	#8,d0
	beq.s	1f
	cmpi.b	#16,d0
	beq.s	2f
	flipped_edges 0x2a, 0x2b, d2, 0x34, d0
	flipped_edges 0x28, 0x29, d3, 0x30, d0
	bra.s	second_box
1:	flipped_edges 0x2a, 0x2b, d2, 0x34, d0
	edges	0x28, 0x29, d3, 0x30, d0
	bra.s	second_box
2:	edges	0x2a, 0x2b, d2, 0x34, d0
	flipped_edges 0x28, 0x29, d3, 0x30, d0

| ---- the second box's roles: bits 6, 4, 2, 0 ----
second_box:
	andi.b	#0x55,d1
	beq.w	finished
	andi.w	#0x55,d1
	add.w	d1,d1
	move.w	second_table(pc,d1.w),d1
	jmp	second_table(pc,d1.w)
second_table:
	.irp	b6, 0, 1
	.irp	b4, 0, 1
	.irp	b2, 0, 1
	.irp	b0, 0, 1
	.org	second_table + \b6 * 0x80 + \b4 * 0x20 + \b2 * 8 + \b0 * 2
	.word	second_\b6\b4\b2\b0 - second_table
	.endr
	.endr
	.endr
	.endr

	.irp	b6, 0, 1
	.irp	b4, 0, 1
	.irp	b2, 0, 1
	.irp	b0, 0, 1
second_\b6\b4\b2\b0:
	.if	\b6
	move.w	a5,(a0)+
	.endif
	.if	\b4
	move.w	a5,(a2)+
	.endif
	.if	\b2
	via	d5
	.endif
	.if	\b0
	via	d7
	.endif
	.if	(\b6 + \b4 + \b2 + \b0) < 4
	bra.w	second_edges
	.endif
	.endr
	.endr
	.endr
	.endr

second_edges:
	move.b	0xe(a5),d0
	andi.b	#0x18,d0
	bne.s	second_flipped
	edges	0x2e, 0x2f, d2, 0x3c, d1
	edges	0x2c, 0x2d, d3, 0x38, d1
	bra.w	finished
second_flipped:
	cmpi.b	#8,d0
	beq.s	1f
	cmpi.b	#16,d0
	beq.s	2f
	flipped_edges 0x2e, 0x2f, d2, 0x3c, d1
	flipped_edges 0x2c, 0x2d, d3, 0x38, d1
	bra.s	finished
1:	flipped_edges 0x2e, 0x2f, d2, 0x3c, d1
	edges	0x2c, 0x2d, d3, 0x38, d1
	bra.s	finished
2:	edges	0x2e, 0x2f, d2, 0x3c, d1
	flipped_edges 0x2c, 0x2d, d3, 0x38, d1

finished:
	swap	d1
	dbra	d1,next
done:	subi.w	#0xb800,d4		| the instruction that followed the call
	jmp	(0xb1fa).l
