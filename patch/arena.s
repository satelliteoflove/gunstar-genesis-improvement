| Keeping the players' ships inside the screen, without the calls.
|
| In the space shooter each ship's handler calls 012BA0 every frame, which calls two
| more routines: one keeps the ship between the top and bottom of the play area
| (012C02), the other between its left and right sides (012BB4). Each pays for a call and
| a return, and every test is a long branch.
|
| This is the same code in one piece with short branches. The two ships' handlers call it
| in place of 012BA0. The other two callers of 012BA0 are left as they were.

	.include "defs.inc"

.equ	TOP,	0xffffa022
.equ	BOTTOM,	0xffffa024
.equ	LEFT,	0xffffa01e
.equ	RIGHT,	0xffffa020

	replace 01568c, 6		| player 1's ship: jsr $12ba0.l
	jsr	arena

	replace 0163ca, 6		| player 2's ship: the same
	jsr	arena

	.text
arena:	cmpi.w	#0x70,4(a5)
	beq.w	9f			| too far for a short branch

| 012C02: top and bottom, measured from the ship's box.
	btst	#0,0x86(a5)
	beq.s	3f
	move.w	0x14(a5),d1
	move.b	0x28(a5),d3
	ext.w	d3
	add.w	d3,d1
	cmp.w	(TOP).w,d1
	bgt.s	1f
	move.w	(TOP).w,0x14(a5)
	sub.w	d3,0x14(a5)
	clr.w	0x16(a5)
	bset	#0,0x47(a5)
	bra.s	3f
1:	move.w	0x14(a5),d1
	move.b	0x29(a5),d3
	ext.w	d3
	add.w	d3,d1
	cmp.w	(BOTTOM).w,d1
	blt.s	3f
	move.w	#0x38,0x82(a5)
	move.w	(BOTTOM).w,0x14(a5)
	sub.w	d3,0x14(a5)
	clr.w	0x16(a5)
	bset	#1,0x47(a5)

| 012BB4: left and right.
3:	btst	#1,0x86(a5)
	beq.s	9f
	move.w	0x10(a5),d0
	cmp.w	(LEFT).w,d0
	bgt.s	4f
	move.w	#0x14,0x84(a5)
	move.w	(LEFT).w,0x10(a5)
	clr.w	0x12(a5)
	bset	#2,0x47(a5)
	rts
4:	cmp.w	(RIGHT).w,d0
	blt.s	9f
	move.w	#0x10,0x84(a5)
	move.w	(RIGHT).w,0x10(a5)
	clr.w	0x12(a5)
	bset	#3,0x47(a5)
9:	rts
