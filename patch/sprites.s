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
.macro loop down, across
	cmpi.b	#FULL,d4
	bge.w	full_at_once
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
	.if	\down + \across
	bra.w	full
	.else
	bra.w	full_plain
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
	rts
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

| ---- objects of one sprite ----
|
| An object with a single sprite went through a routine of its own (001EE2), called from
| the loop over the objects. The same instructions are here with the call, the return
| and the branch back to the loop taken out, short branches in place of long ones, and
| the rare cases (a position off the top or the side) branched to instead of around.
| About 30 cycles less a sprite.

	replace 001c7a, 6		| the call, and the branch to the loop's end
	jmp	single

	.text
single:	cmpi.b	#FULL,d4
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
	bcc.s	6f
2:	move.w	d6,(a3)+
	move.w	8(a5),d0
	addq.b	#1,d4
	move.b	d4,d0
	move.w	d0,(a3)+
	move.w	0xe(a5),(a3)+
	move.b	0xa(a5),d5
	ext.w	d5
	add.w	0x10(a5),d5
	cmpi.w	#0x200,d5
	bcc.s	7f
	tst.w	d5
	bne.s	4f
3:	addq.w	#1,d5
4:	move.w	d5,(a3)+
	move.w	a3,LAYER_END(a1)
5:	jmp	(0x1c94).l		| the loop's end
6:	clr.w	d6
	bra.s	2b
7:	clr.w	-6(a3)
	andi.w	#0x1ff,d5
	bne.s	4b
	bra.s	3b
