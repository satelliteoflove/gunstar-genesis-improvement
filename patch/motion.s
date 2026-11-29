| Moving the objects: one test for "nothing to do" in place of two or three.
|
| Once a frame, 01F6F6 goes down the frame's list of objects (FFED00, FFF75A entries) and
| moves each by its speed: across if bit 3 of the record's byte 2 is set, down if bit 2 is
| set. There are two copies of the loop. The one used while the camera is moving (01F79E)
| also takes the camera's movement off the position of objects with bit 0 set, which
| keeps them still on the screen.
|
| Most objects in the list have none of those bits set, since their handlers move them,
| and the game's loop spent 74 cycles finding that out (90 with the camera moving): fetch
| the byte, test it for zero, then test each bit with a long branch. Here the byte is
| masked down to those bits first, and one branch passes the object by: 44 cycles. An
| object that does move goes through the same sums in the same order.
|
| The last entry of the list is left to the game's own loop, so that d2, d3, d4, a4, a5
| and the flags come out of the routine exactly as they did. The register borrowed for
| the mask is put back before that.

	.include "defs.inc"

.equ	LIST,		0xffffed00

| Camera still: d4 = entries - 1, d5 = 3, d6 = 2.
	replace 01f832, 6		| lea $ed00.w,a4 and the loop's first instruction
	jmp	still

	.text
still:	lea	(LIST).w,a4
	tst.w	d4
	beq.s	4f			| one entry: all of it is the game's
	move.l	d7,-(sp)
	subq.w	#1,d4
1:	movea.w	(a4)+,a5
	moveq	#0x0c,d7
	and.b	2(a5),d7
	beq.s	3f
	btst	d5,d7
	beq.s	2f
	move.l	0x18(a5),d3
	add.l	d3,0x10(a5)
2:	btst	d6,d7
	beq.s	3f
	move.l	0x1c(a5),d3
	add.l	d3,0x14(a5)
3:	dbra	d4,1b
	move.l	(sp)+,d7
4:	movea.w	(a4)+,a5		| the last entry, in the game's loop
	clr.w	d4
	jmp	(0x1f838).l

| Camera moving: d0 and d1 = how far it moved, d4 = entries - 1, d5 = 3, d6 = 2, d7 = 0.
	replace 01f79a, 6		| the same two instructions of the other loop
	jmp	moving

	.text
moving:	lea	(LIST).w,a4
	tst.w	d4
	beq.s	5f
	move.l	d5,-(sp)
	subq.w	#1,d4
1:	movea.w	(a4)+,a5
	moveq	#0x0d,d5
	and.b	2(a5),d5
	beq.s	4f
	btst	#3,d5
	beq.s	2f
	move.l	0x18(a5),d3
	add.l	d3,0x10(a5)
2:	btst	d6,d5
	beq.s	3f
	move.l	0x1c(a5),d3
	add.l	d3,0x14(a5)
3:	btst	d7,d5
	beq.s	4f
	sub.w	d0,0x10(a5)
	sub.w	d1,0x14(a5)
4:	dbra	d4,1b
	move.l	(sp)+,d5
5:	movea.w	(a4)+,a5
	clr.w	d4
	jmp	(0x1f7a0).l
