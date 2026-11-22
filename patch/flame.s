| The flame's segments: their handler written straight through.
|
| A flame is up to six segments for each player, and each one's handler (0196F4) ran
| every frame as a string of calls to small shared routines: a hit-spark check, the
| flicker that shares the sprite table between two players' shots, the animation, the
| priority bit, the position from the owner's trail, and a test against the background.
| Each call paid for the call and the return, and three of them fetched the owner's
| record again. With two flaming players that's a dozen segments at about a thousand
| cycles each.
|
| This is the same handler with those routines' instructions written in place, in the same
| order, so it does the same reads and writes. The owner's record is fetched twice
| instead of four times. It comes to about 190 cycles less for each segment. The shared
| routines stay where they are for the other shots.

	.include "defs.inc"

.equ	PLAYERS,	0xffffa200	| 3 when both are playing
.equ	FRAME_BIT,	0xffffa001	| bit 0 alternates each frame
.equ	SCROLL_X,	0xffffa954
.equ	SCROLL_Y,	0xffffa956
.equ	PLANE,		0xffff0000	| the copy of plane A
.equ	TILE_KINDS,	0xffff7800	| a byte for each tile
.equ	KIND_BITS,	0xbbae		| the game's table: a tile's kind to its bits
.equ	ANIMATE,	0x21e8

	replace 0196f4, 8		| the handler's first two instructions
	jmp	flame

	.text
flame:	btst	#6,0x22(a5)		| 01A1EA: has it hit something?
	beq.s	1f
	jsr	(0x1a1f6).l		| the rest of that routine: start a spark
1:	move.w	4(a5),d0
	bne.s	2f
	jsr	(0x19d88).l		| a new segment is set up, as before
	move.w	#0x8040,2(a5)
	clr.b	9(a5)
	clr.w	0xc(a5)
	jsr	(0x19f0e).l
	move.w	#4,4(a5)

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
	jmp	(0x18ce2).l		| the owner has stopped firing: the game's own exit

| The game's table at 0197DE: the animation for each place in the flame.
animations:
	.long	0x197fe, 0x197fe, 0x1981a, 0x19836
	.long	0x19836, 0x19836, 0x19836, 0x19836

| 0197CE: animate, with the table for this segment's place in the flame.
7:	move.w	0x4a(a5),d0
	asl.w	#2,d0
	movea.l	animations(pc,d0.w),a0
	jsr	(ANIMATE).l

| 019DFA: take the owner's priority bit. It has to follow the animation, which writes
| the same byte.
	movea.w	0x4c(a5),a0
	tst.w	0xe(a0)
	bmi.s	8f
	bclr	#7,0xe(a5)
	bra.s	9f
8:	bset	#7,0xe(a5)

| 019772: the position. The first segment adds to the owner's trail; the others read it.
9:	lea	0x100(a0),a1
	move.w	0xa4(a0),d2
	tst.w	0x4a(a5)
	bne.s	10f
	move.w	0x9e(a0),d3
	add.w	0x10(a0),d3
	move.w	d3,d0
	move.w	d0,0x10(a5)
	asl.w	#4,d3
	move.w	d3,2(a1,d2.w)
	move.w	0xa0(a0),d3
	add.w	0x14(a0),d3
	move.w	d3,d1
	move.w	d1,0x14(a5)
	asl.w	#4,d3
	move.w	d3,6(a1,d2.w)
	bra.s	11f
10:	sub.w	0x50(a5),d2
	andi.w	#0x78,d2
	move.w	2(a1,d2.w),d0
	asr.w	#4,d0
	move.w	d0,0x10(a5)
	move.w	6(a1,d2.w),d1
	asr.w	#4,d1
	move.w	d1,0x14(a5)

| 00BB74: what kind of background tile is at that position?
11:	add.w	(SCROLL_X).w,d0
	add.w	(SCROLL_Y).w,d1
	lsr.w	#2,d0
	andi.w	#0x7e,d0
	lsl.w	#4,d1
	andi.w	#0x1f80,d1
	add.w	d1,d0
	lea	(PLANE).l,a0
	move.w	(a0,d0.w),d0
	andi.w	#0x7ff,d0
	lea	(TILE_KINDS).l,a0
	clr.w	d1
	move.b	(a0,d0.w),d1
	beq.s	13f
	lea	(KIND_BITS).l,a0
	move.b	(a0,d1.w),d1
	lea	(TILE_KINDS).l,a0	| as the routine left A0; the flags aren't touched
	beq.s	13f

| The flame has met something solid: cut the trail there.
	movea.w	0x4c(a5),a0
	move.w	0xa4(a0),d2
	lea	0x100(a0),a0
	sub.w	0x50(a5),d2
	andi.w	#0x78,d2
	btst	#0,d1
	beq.s	12f
	clr.w	(a0,d2.w)
12:	btst	#1,d1
	beq.s	13f
	clr.w	4(a0,d2.w)
13:	rts
