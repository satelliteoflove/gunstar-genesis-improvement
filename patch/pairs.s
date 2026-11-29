| The players' shots against the enemies, with short branches.
|
| Once a frame, after the collision lists are made, 00B532 tests every enemy on its list
| (B980) against every player's shot on its list (B8C0): four comparisons of their boxes'
| edges, and if all four overlap, the hit is marked on both. With flame most pairs are
| turned away by one of the comparisons, and every one of those branches, taken or not,
| was a long branch, which costs 4 cycles more than a short one when it isn't taken.
|
| This is the same routine with short branches, and the code for a hit moved after the
| loops so that the loops' branches reach. The comparisons, the order of the pairs and
| everything written are the same as the game's.

	.include "defs.inc"

.equ	ENEMIES,	0xfffff738	| how many on the enemies' list
.equ	SHOTS,		0xfffff736	| how many on the shots' list

	replace 00b532, 8		| move.w $f738.w,d6 and the beq.w after it
	jmp	pairs

	.text
pairs:	move.w	(ENEMIES).w,d6
	beq.s	9f
	subq.w	#1,d6
	move.w	(SHOTS).w,d7
	beq.s	9f
	subq.w	#1,d7
	move.w	d7,d5
	lea	(0xffffb8c0).w,a2
	lea	(0xffffb980).w,a0
| For each enemy that can still be hit this frame:
1:	movea.w	(a0)+,a4
	btst	#5,0x22(a4)
	bne.s	8f
	btst	#1,0x22(a4)
	bne.s	8f
	btst	#2,0x23(a4)
	bne.s	8f
	move.w	d5,d7
	move.w	0x30(a4),d0
	move.w	0x32(a4),d1
	move.w	0x34(a4),d2
	move.w	0x36(a4),d3
	movea.l	a2,a1
| each shot:
2:	movea.w	(a1)+,a5
	cmp.w	0x3e(a5),d2
	bgt.s	7f
	cmp.w	0x38(a5),d1
	blt.s	7f
	cmp.w	0x3c(a5),d3
	blt.s	7f
	cmp.w	0x3a(a5),d0
	bgt.s	7f
	btst	#6,0x22(a5)		| the shot has hit something already
	bne.s	7f
	cmpa.w	a4,a5
	bne.s	hit
7:	dbra	d7,2b
8:	dbra	d6,1b
9:	rts

| A hit: each notes the other, the enemy takes the shot's flags and loses the shot's
| damage from its vitality, unless that is already below zero. Then on to the next enemy.
hit:	bset	#5,0x22(a4)
	bset	#6,0x22(a5)
	move.w	a4,0x40(a5)
	move.w	a5,0x42(a4)
	move.b	0x23(a5),d4
	andi.b	#0x20,d4
	lsr.b	#1,d4
	andi.b	#0xef,0x23(a4)
	or.b	d4,0x23(a4)
	move.b	0x23(a5),d4
	andi.b	#0xc0,d4
	andi.b	#0x3f,0x23(a4)
	or.b	d4,0x23(a4)
	tst.w	0x24(a4)
	bmi.s	8b
	move.w	0x26(a5),d4
	sub.w	d4,0x24(a4)
	bra.s	8b
