| Lightning and chaser together: the shot's handler written straight through.
|
| With lightning and chaser both held, a player fires a stream of bolts that follow one
| another: about fourteen on screen with two players. Each one's handler (019206) ran
| every frame as calls to five small routines: the hit-spark check, the flicker that
| shares the sprite table between two players' shots, the position (the first bolt
| steers, the rest copy theirs from the trail the first leaves in the owner's record),
| the picture for the bolt's direction, and the owner's priority bit.
|
| This is the usual case with those routines' instructions written in place, in the same
| order: a bolt that is set up, whose owner is still firing. The owner's record is
| fetched once instead of three times. The first bolt of a stream still calls the game's
| code to steer, and a bolt in any other state goes back to the game's handler. About
| 180 cycles less for each bolt of the 780.

	.include "defs.inc"

.equ	PLAYERS,	0xffffa200	| 3 when both are playing
.equ	FRAME_BIT,	0xffffa001	| bit 0 alternates each frame
.equ	PICTURES,	0x19634		| the game's table: six bytes for each direction

	replace 019206, 8		| the call to the spark check, and the state's fetch
	jmp	bolt

	.text
bolt:	btst	#6,0x22(a5)		| 01A1EA: has it hit something?
	beq.s	1f
	jsr	(0x1a1f6).l
1:	move.w	4(a5),d0
	subq.w	#4,d0
	beq.s	2f
	jmp	(0x19214).l		| being set up, or dying: the game's code, with these flags

| 019E16: with two players, each one's shots are drawn and tested on alternate frames.
2:	cmpi.b	#3,(PLAYERS).w
	bne.s	3f
	btst	#7,0x23(a5)
	beq.s	4f
	btst	#0,(FRAME_BIT).w
	beq.s	5f
3:	move.b	#0x40,0x21(a5)
	bset	#7,2(a5)
	bra.s	6f
4:	btst	#0,(FRAME_BIT).w
	beq.s	3b
5:	clr.b	0x21(a5)
	bclr	#7,2(a5)

6:	movea.w	0x4c(a5),a0		| the owner
	btst	#5,0x96(a0)
	bne.s	7f
	jmp	(0x19256).l		| the owner has stopped firing

| 0192B6: the position.
7:	tst.w	0x4a(a5)
	bne.s	8f
	jsr	(0x192e2).l		| the first bolt steers: the game's code
	bra.s	9f
8:	lea	0x100(a0),a1		| the others copy from the owner's trail
	move.w	0x50(a5),d0
	andi.w	#0xf8,d0
	move.w	(a1,d0.w),6(a5)
	move.w	4(a1,d0.w),0x10(a5)
	move.w	6(a1,d0.w),0x14(a5)

| 019616: the picture and attribute word for the bolt's direction.
9:	move.b	6(a5),d0
	andi.w	#0xf8,d0
	lsr.w	#1,d0
	move.w	d0,d1
	lsr.w	#1,d1
	add.w	d1,d0
	lea	(PICTURES).l,a0
	adda.w	d0,a0
	move.l	(a0)+,8(a5)
	move.w	(a0),0xe(a5)

| 019DFA: take the owner's priority bit.
	movea.w	0x4c(a5),a0
	tst.w	0xe(a0)
	bmi.s	10f
	bclr	#7,0xe(a5)
	bra.s	11f
10:	bset	#7,0xe(a5)
11:	addq.w	#8,0x50(a5)
	rts
