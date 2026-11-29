| The status bars: each player's, when nothing about it is changing.
|
| Every frame 00AB08 brings a player's part of the status bar up to date, as a string of
| seven calls. Four of them (00AD22, 00AE50, 00AD8A, 00ADF0) do something only when a
| bit of the record's byte 81 is set, which happens when the player picks up or swaps a
| weapon; the rest of the time each one tests its bit and returns. Another (00AB48) is a
| single test of whether the player is in the game. With the calls and returns, the long
| branches and the test of which player it is repeated in each piece, a player's bar took
| about 840 cycles a frame.
|
| Here, when the player is in the game and byte 81 is 0, the work is written straight
| through: the two weapon icons (00AEEA, which still calls the game's 00AF42 for each,
| since that's where its table of icons is) and the vitality bar's color (00B0FE), with
| the player known once. Anything else goes back to the game's own code at the point it
| would have reached, with the same registers, so it does what it always did. The four
| calls that are skipped would only have changed the flags, which the code after them
| sets again before looking.

	.include "defs.inc"

.equ	PLAYERS,	0xffffa200	| bit 0 player 1 in the game, bit 1 player 2
.equ	DEMO,		0xffffa281	| bit 0 hides the weapons' icons
.equ	FLAGS,		0xfffff705
.equ	PADS,		0xfffff706	| the two pads' buttons pressed this frame (F706, F707)
.equ	FRAMES,		0xffffa280

	replace 00ab08, 8		| tst.w $d6(a5) and the bne.w after it
	jmp	bars

| The weapon icons for one player (00AEEA), with the addresses of that player's two.
.macro icons first, second
	lea	(\first).w,a0
	move.w	0x6e(a5),d0
	btst	#0,0x72(a5)
	bne.s	1f
	btst	#0,(DEMO).w
	beq.s	1f
	clr.w	d0
1:	jsr	(0xaf42).l
	lea	(\second).w,a0
	move.w	0x70(a5),d0
	btst	#1,0x72(a5)
	bne.s	2f
	btst	#0,(DEMO).w
	beq.s	2f
	clr.w	d0
2:	jsr	(0xaf42).l
.endm

	.text
bars:	tst.w	0xd6(a5)
	bne.s	1f
	jmp	(0xab10).l		| the first frame in this state: the game sets it up
1:	cmpa.w	#0xa400,a5		| 00AB48: is this player in the game?
	bne.s	2f
	btst	#0,(PLAYERS).w
	bra.s	3f
2:	btst	#1,(PLAYERS).w
3:	bne.s	4f
	jmp	(0xab28).l		| not in the game: the game's code from there
4:	tst.b	0x81(a5)
	beq.s	5f
	jmp	(0xab30).l		| something to show: the whole string of calls
5:	cmpa.w	#0xa400,a5
	bne.s	6f
	icons	0xffffe004, 0xffffe00c
	bra.s	bar
6:	icons	0xffffe014, 0xffffe01c

| 00B0FE: the vitality bar's color, in d2, with the game's branches made short.
bar:	move.b	(FLAGS).w,d0
	bpl.s	1f
	btst	#6,d0
	beq.s	1f
	move.b	(PADS).w,d0
	or.b	(PADS + 1).w,d0
	andi.b	#0x40,d0
	bne.s	7f
1:	clr.w	d1
	move.w	0x24(a5),d0
	bmi.s	5f
	beq.s	5f
	addq.w	#1,d1
	cmpi.w	#0xa,d0
	blt.s	2f
	addq.w	#1,d1
	cmpi.w	#0x19,d0
	blt.s	2f
	addq.w	#1,d1
	cmpi.w	#0x32,d0
	bge.s	8f
2:	move.w	(FRAMES).w,d0
	andi.w	#3,d0
	beq.s	7f
	cmp.w	d1,d0
	bgt.s	4f
	blt.s	8f
3:	bset	#2,0x81(a5)
4:	move.w	#0x4000,d2
	bra.s	9f
5:	move.w	(FRAMES).w,d0
	andi.w	#3,d0
	beq.s	3b
	bra.s	4b
7:	bset	#2,0x81(a5)
8:	move.w	#0x6000,d2

| 00B0B0: the bar's color is written only when byte 81 says so.
9:	tst.b	0x81(a5)
	bne.s	10f
	rts
10:	jmp	(0xb0b8).l
