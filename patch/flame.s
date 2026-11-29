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
| order, so it does the same reads and writes. The animation (0021E8) is written in place
| too, and the owner's record is fetched once instead of four times. The shared routines
| stay where they are for the other shots.
|
| With flame in both weapon slots, or chaser and flame, the segments have other handlers
| (019852 and 019B3E). They are done the same way further down.

	.include "defs.inc"

.equ	PLAYERS,	0xffffa200	| 3 when both are playing
.equ	FRAME_BIT,	0xffffa001	| bit 0 alternates each frame
.equ	SCROLL_X,	0xffffa954
.equ	SCROLL_Y,	0xffffa956
.equ	PLANE,		0xffff0000	| the copy of plane A
.equ	TILE_KINDS,	0xffff7800	| a byte for each tile
.equ	KIND_BITS,	0xbbae		| the game's table: a tile's kind to its bits
.equ	ANIMATE,	0x21e8

| A segment that is set up, from the flicker on. `stopped` is where the game goes when
| the owner has let go of fire, and `table` names this copy of the animation table.
.macro segment table, stopped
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
	jmp	(\stopped).l		| the owner has stopped firing: the game's own code for that

| Two rarer turns of the animation below: a picture's first frame, and the end of a
| sequence that goes back to its start.
71:	move.w	0xc(a5),d0
	bra.s	73f
72:	move.w	d1,d0
	bra.s	73f

| The game's table at 0197DE: the animation for each place in the flame.
\table:
	.long	0x197fe, 0x197fe, 0x1981a, 0x19836
	.long	0x19836, 0x19836, 0x19836, 0x19836

| 0197CE: animate, with the table for this segment's place in the flame. The animation
| itself is 0021E8's instructions with short branches, reading the table through A1
| where the game used A0, so that A0 still holds the owner afterwards. A1 is set again
| below before anything reads it.
7:	move.w	0x4a(a5),d0
	asl.w	#2,d0
	movea.l	\table(pc,d0.w),a1
	move.b	9(a5),d0		| frames left of this picture
	beq.s	71b
	cmpi.b	#0xff,d0		| a picture that stays
	beq.s	79f
	subq.b	#1,9(a5)
	bne.s	79f
	move.w	0xc(a5),d0		| the next picture
	addq.w	#6,d0
73:	move.l	(a1,d0.w),d1
	bmi.s	72b
	move.l	d1,8(a5)
	move.w	4(a1,d0.w),0xe(a5)
	move.w	d0,0xc(a5)

| 019DFA: take the owner's priority bit. It has to follow the animation, which writes
| the same byte. The game fetched the owner again here; A0 still holds it.
79:	tst.w	0xe(a0)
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
.endm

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
	segment	animations, 0x18ce2


| ---- flame and flame together ----
|
| With flame in both of a player's weapon slots, the segments have another handler
| (019852). It is the same string of calls as the single flame's from the flicker on, so
| it gets the same code. Only what it does while being set up, and when the owner lets go
| of fire, is its own, and both of those go back to the game's code.

	replace 019852, 8		| the call to the spark check, and the state's fetch
	jmp	double_flame

	.text
double_flame:
	btst	#6,0x22(a5)		| 01A1EA
	beq.s	1f
	jsr	(0x1a1f6).l
1:	move.w	4(a5),d0
	subq.w	#4,d0
	beq.s	2f
	jmp	(0x19860).l		| being set up, or dying: the game's code, with these flags
	segment	double_animations, 0x198d6

| ---- chaser and flame together ----
|
| With chaser and flame both held, the flame's segments have another handler (019B3E),
| put together from small routines the same way: the hit-spark check, the flicker, the animation, the priority
| bit, the flame's own movement (first segment only), the position kept in or read from
| the owner's trail, and a last routine that does something only for the first segment.
| Seven calls for each segment in every frame.
|
| Here the usual case is written straight through: a segment that is already set up,
| whose owner is still firing. For every segment but the first, three of those routines
| come down to copying the position from the trail. The first segment still calls the
| game's routines for its movement and what follows, and a segment in any other state
| goes back to the game's handler. About 270 cycles less for each segment.

	replace 019b3e, 8		| the call to the spark check, and the state's fetch
	jmp	combined_flame

	.text
combined_flame:
	btst	#6,0x22(a5)		| 01A1EA
	beq.s	1f
	jsr	(0x1a1f6).l
1:	move.w	4(a5),d0
	subq.w	#4,d0
	beq.s	2f
	jmp	(0x19b4c).l		| being set up, or dying: the game's code, with these flags

| 019E56: the flicker, as above but with another value for byte 21.
2:	cmpi.b	#3,(PLAYERS).w
	bne.s	3f
	btst	#7,0x23(a5)
	beq.s	4f
	btst	#0,(FRAME_BIT).w
	beq.s	5f
3:	move.b	#0xc0,0x21(a5)
	bset	#7,2(a5)
	bra.s	6f
4:	btst	#0,(FRAME_BIT).w
	beq.s	3b
5:	clr.b	0x21(a5)
	bclr	#7,2(a5)

6:	movea.w	0x4c(a5),a0		| the owner
	btst	#5,0x96(a0)
	bne.s	7f
	jmp	(0x19ba4).l		| the owner has stopped firing

| The game's table at 019D68.
combined_animations:
	.long	0x19836, 0x19836, 0x19836, 0x19836
	.long	0x1981a, 0x1981a, 0x197fe, 0x197fe

| 019D58: animate.
7:	move.w	0x4a(a5),d0
	asl.w	#2,d0
	movea.l	combined_animations(pc,d0.w),a0
	jsr	(ANIMATE).l

| 019DFA: the owner's priority bit.
	movea.w	0x4c(a5),a0
	tst.w	0xe(a0)
	bmi.s	8f
	bclr	#7,0xe(a5)
	bra.s	9f
8:	bset	#7,0xe(a5)

9:	tst.w	0x4a(a5)
	bne.s	10f
| The first segment: it moves by itself (019CCE, from past its test of 4A), leaves its
| position in the trail (019D24) and may end the flame (019C60).
	jsr	(0x19cd6).l
	jsr	(0x19d24).l
	jsr	(0x19c60).l
	bra.s	11f
| Any other: 019CCE does nothing, 019D24 copies the position from the trail, and 019C60
| fetches 4A and returns. A0 is still the owner.
10:	lea	0x100(a0),a1
	move.w	0x50(a5),d0
	andi.w	#0xf8,d0
	move.l	(a1,d0.w),0x10(a5)
	move.l	4(a1,d0.w),0x14(a5)
	move.w	0x4a(a5),d0
11:	addq.w	#8,0x50(a5)
	rts

| ---- firing the flame ----
|
| While a player holds fire with flame and flame, the player's own handler goes through
| 0185FC every frame. It was four calls: the aim (017A18), the trail the segments follow
| (01852C), the muzzle flash (018B08, which itself called 018BC2) and the firing sound's
| countdown (0186A8). The trail is 16 points, each with a speed added to its position
| across and down, done by a loop of 16 turns.
|
| Here the last three are written in place, the trail's loop is written out 32 times
| (a word added to the word after it, as the loop did, so its counter isn't needed: D0
| was set from the record right after it), and the usual way out, when the flame already
| has all its segments, returns here. The firing sound is still asked for through the
| game's routine (003196). Anything else goes back to the game's code where it was.

	replace 0185fc, 6		| btst #4,$69(a5): is fire held?
	jmp	firing

	.text
firing:	btst	#4,0x69(a5)
	bne.s	1f
	jmp	(0x1866a).l		| fire let go: the game's code
1:	move.w	#0x800,d7
	jsr	(0x17a18).l		| the aim

| 01852C: move the trail's points along.
	lea	0x100(a5),a0
	movea.l	a0,a1
	.rept	32
	move.w	(a1)+,d1
	add.w	d1,(a1)+
	.endr
	move.w	0xa4(a5),d0		| where the next point goes
	addq.w	#8,d0
	andi.w	#0x78,d0
	move.w	d0,0xa4(a5)
	move.b	0x9a(a5),d1		| its speed, from the aim and the game's sine table
	andi.w	#0xff,d1
	lsl.w	#1,d1
	lea	(0x297fc).l,a1
	move.w	(a1,d1.w),d2
	asr.w	#7,d2
	move.w	d2,(a0,d0.w)
	move.w	-0x80(a1,d1.w),d2
	asr.w	#7,d2
	move.w	d2,4(a0,d0.w)

| 018B08 and 018BC2: the muzzle flash, in the record kept for each player's.
	bset	#3,0x96(a5)
	cmpa.w	#0xa400,a5
	bne.s	2f
	lea	(0xffffc320).w,a4
	bra.s	3f
2:	lea	(0xffffc6e0).w,a4
3:	clr.w	4(a4)
	move.w	#0x374,(a4)
	move.w	a5,0x4a(a4)
	move.b	0x20(a5),d0
	subq.b	#8,d0
	bpl.s	4f
	clr.b	d0
4:	move.b	d0,0x20(a4)
	move.w	0xe(a5),0xe(a4)

| 0186A8: the firing sound, every third frame.
	tst.w	0xba(a5)
	bne.s	5f
	move.w	#2,0xba(a5)
	move.b	#0xbf,d0
	jsr	(0x3196).l
	bra.s	6f
5:	subq.w	#1,0xba(a5)

| 01861A: are there segments still to put out?
6:	move.w	0x98(a5),d0
	cmpi.w	#8,d0
	bge.s	7f
	jmp	(0x18626).l		| yes: the game's code
7:	rts
