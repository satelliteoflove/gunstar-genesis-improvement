| Sprites: the loop over an object's pieces in four versions, and single sprites in line.
|
| An object's picture is a list of pieces, and 001F50 writes one sprite table entry for
| each. Its loop handled every piece the general way: it tested whether the object is
| flipped top to bottom, jumped through a register to the code for flipped left to right
| or not, and kept a copy of the piece's size in case a flip needed it. That's the same
| answer for every piece of an object, 30 to 60 pieces a frame.
|
| Here the loop is written four times, one for each combination of flips, and the object
| chooses its loop once. Each version does only what its case needs: 184 cycles a piece
| with no flip, against 228. The entries written are the same, byte for byte, and so is
| every register and flag on the way out, for both ways out (the list's end, and a full
| sprite table).
|
| A piece is six bytes: the tile word (its top bit marks the last piece), the size word,
| and the offsets down and across from the object's position. On the way in: D7 has the
| object's flip and palette bits, D2 its first tile, D5 and D6 its position, D4 the number
| of entries so far, A3 the next entry and A4 the pieces.

	.include "defs.inc"

.equ	FULL,		0x50		| the sprite table holds 80
.equ	LAYER_END,	-0x41fa		| (a1): where the object's layer keeps its chain's end

	replace 001f84, 6		| btst #11,d7 and the branch on it
	jmp	pieces

	.text

| One version of the loop. `down` and `across` say whether that flip is on.
| With `inline` it is the copy inside the loop over the objects (see `draw` below), which
| goes on to the next object where the other returns.
.macro loop down, across, inline=0
	cmpi.b	#FULL,d4
	.if	\inline
	bge.w	draw_full
	.else
	bge.w	full_at_once
	.endif
	.if	(\down + \across) == 0
	move.w	#0x7fff,d1		| D1 is free in this version
	.endif
1:	move.w	(a4)+,d3
	move.w	(a4)+,d0
	.if	\down
	move.w	d0,d1
	.endif
	swap	d0
	move.b	(a4)+,d0
	ext.w	d0
	.if	\down
	neg.w	d0
	lsr.w	#5,d1
	andi.w	#0x18,d1
	addq.w	#8,d1
	sub.w	d1,d0
	.endif
	add.w	d6,d0
	cmpi.w	#0x200,d0
	bcc.s	5f
2:	addq.b	#1,d4
	swap	d0
	move.b	d4,d0
	move.l	d0,(a3)+
	move.w	d3,d0
	.if	\down + \across
	andi.w	#0x7fff,d0
	.else
	and.w	d1,d0
	.endif
	eor.w	d7,d0
	add.w	d2,d0
	move.w	d0,(a3)+
	move.b	(a4)+,d0
	ext.w	d0
	.if	\across
	neg.w	d0
	move.b	-4(a4),d1
	add.w	d1,d1
	andi.w	#0x18,d1
	subq.w	#1,d1
	sub.w	d1,d0
	.endif
	add.w	d5,d0
	cmpi.w	#0x200,d0
	bcc.s	6f
	tst.w	d0
	bne.s	4f
3:	addq.w	#1,d0
4:	move.w	d0,(a3)+
	add.w	d3,d3
	bcs.s	7f
	cmpi.b	#FULL,d4
	blt.s	1b
	.if	\inline
	.if	\down + \across
	bra.w	draw_full
	.else
	bra.w	draw_full_plain
	.endif
	.else
	.if	\down + \across
	bra.w	full
	.else
	bra.w	full_plain
	.endif
	.endif
5:	clr.w	d0			| too far up or down: at the top, out of sight
	bra.s	2b
6:	clr.w	-6(a3)			| too far left or right: out of sight, and wrapped
	andi.w	#0x1ff,d0
	bne.s	4b
	bra.s	3b
7:
	.if	(\down + \across) == 0
	move.w	-4(a4),d1		| what the game's loop left in D1
	.endif
	move.w	a3,LAYER_END(a1)
	.if	\inline
	swap	d2
	dbra	d2,draw
	jmp	(0x1c98).l
	.else
	rts
	.endif
.endm

pieces:	btst	#11,d7
	bne.w	flipped_across
	lea	(0x1ff0).l,a0		| the game's loop kept one of two addresses here
	btst	#12,d7
	bne.w	down_only
	loop	0, 0
down_only:
	loop	1, 0
flipped_across:
	lea	(0x1fe0).l,a0
	subi.w	#9,d5
	btst	#12,d7
	bne.w	both
	loop	0, 1
both:	loop	1, 1

| The table filled up partway through an object. The game's loop left without noting the
| chain's end, and so does this.
full_plain:
	move.w	-4(a4),d1
full:
full_at_once:
	cmpi.b	#FULL,d4
	rts

| ---- the loop over the objects ----
|
| The loop that goes through the frame's list of objects to draw (001C6E) called a routine
| for an object of one sprite (001EE2) and another for one of several pieces (001F50). In
| the space shooter's boss fight nearly every object of the second sort has one piece, two
| dozen of them a frame, so the call, the return and the setting up cost more than the
| piece.
|
| Here the loop holds both routines. An object of one sprite gets the same instructions
| with short branches, and the rare cases (a position off the top or the side) branched to
| instead of around. An object of several pieces gets 001F50's first part and then its own
| copy of the four loops above, each ending with the loop's own step to the next object.
| One thing isn't done that 001F50 did: it left one of two addresses in A0 for its loop to
| jump through. Nothing reads A0 before it is loaded again: the next object loads it, the
| animation step (001DE4) doesn't use it, and after the last object the join (001EAE)
| loads it. The players' sprites still go through 001F50 and the loops above.
|
| The entries written are the same, and so is every other register at each point where the
| game's loop went on to the next object or left.

	replace 001c6e, 6		| the loop's first two instructions
	jmp	draw

	.text
| An object that isn't drawn. Its animation still steps if it has one: the game's own
| code does that and comes back to the loop's step at 001C94.
hidden:	beq.s	1f
	add.b	d7,d7
	bpl.s	1f
	add.b	d7,d7
	bpl.s	1f
	jmp	(0x1cae).l
1:	dbra	d2,draw
	jmp	(0x1c98).l

| An object of one sprite, the rare cases.
6:	clr.w	d6			| too far up or down: at the top, out of sight
	bra.s	2f
7:	addq.w	#1,d5			| across is 0, or 0x200 and over
	cmpi.w	#0x200,d5
	bcs.s	3f
	clr.w	-6(a3)			| too far left or right: out of sight, and wrapped
	andi.w	#0x1ff,d5
	bne.s	4f
3:	addq.w	#1,d5			| 0 would hide the sprites after it
	bra.s	4f

draw:	movea.w	(a2)+,a5
	move.b	2(a5),d7
	bpl.s	hidden
	add.b	d7,d7
	bmi.s	several
	cmpi.b	#FULL,d4
	bge.s	5f
	move.b	0x20(a5),d0		| the object's layer
	andi.w	#0xfc,d0
	movea.w	d0,a1
	movea.w	LAYER_END(a1),a0
	move.b	d4,-5(a0)		| link the layer's last sprite to this one
	move.b	0xb(a5),d6
	ext.w	d6
	add.w	0x14(a5),d6
	tst.b	3(a5)
	bmi.s	1f
	add.w	(0xffffa012).w,d6	| the screen's shake
1:	cmpi.w	#0x200,d6
	bcc.s	6b
2:	move.w	d6,(a3)+
	move.w	8(a5),d0
	addq.b	#1,d4
	move.b	d4,d0
	move.w	d0,(a3)+
	move.w	0xe(a5),(a3)+
	move.b	0xa(a5),d5
	ext.w	d5
	add.w	0x10(a5),d5
	subq.w	#1,d5			| one test for both 0 and 0x200 and over
	cmpi.w	#0x1ff,d5
	bcc.s	7b
	addq.w	#1,d5
4:	move.w	d5,(a3)+
	move.w	a3,LAYER_END(a1)
5:	dbra	d2,draw
	jmp	(0x1c98).l		| after the loop

| An object of several pieces.
several:
	movea.l	8(a5),a4
	add.b	d7,d7
	bpl.s	1f
	jsr	(0x1de4).l		| its animation's step
1:	swap	d2
	move.w	0xe(a5),d7
	move.w	d7,d2
	andi.w	#0xf800,d7
	andi.w	#0x7ff,d2
	move.w	0x10(a5),d5
	move.w	0x14(a5),d6
	tst.b	3(a5)
	bmi.s	1f
	add.w	(0xffffa012).w,d6
1:	move.b	0x20(a5),d0
	andi.w	#0xfc,d0
	movea.w	d0,a1
	movea.w	LAYER_END(a1),a0
	move.b	d4,-5(a0)
	btst	#11,d7
	bne.w	draw_across
	btst	#12,d7
	bne.w	draw_down
	loop	0, 0, 1
draw_down:
	loop	1, 0, 1
draw_across:
	subi.w	#9,d5
	btst	#12,d7
	bne.w	draw_both
	loop	0, 1, 1
draw_both:
	loop	1, 1, 1

| The table filled up partway through an object, or was full already.
draw_full_plain:
	move.w	-4(a4),d1
draw_full:
	swap	d2
	dbra	d2,draw
	jmp	(0x1c98).l
