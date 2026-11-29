| The space shooter: don't refill plane A's scroll lines with the value they already hold.
|
| On the space shooter the screen scrolls line by line (that's how the stars stream), so
| the game's scroll routine at 00A434 writes plane A's scroll position into all 224 lines
| of the scroll table every frame: 3,200 cycles. The camera moves a quarter of a pixel a
| frame, so three frames in four the value is the one already there.
|
| The patch remembers the value it last filled with, the frame it did so in, and where the
| table was. If the fill ran in the frame just before this one, with the same value, to the
| same table, it's skipped. Anything else and the fill is done as before. It's limited
| to the space shooter, whose code is known not to write plane A's lines any other way.

	.include "defs.inc"

.equ	STAGE,		0xffffa204	| stage times 4; 20 is the space shooter
.equ	FRAMES_DONE,	0xffffa280	| counts frames of game
.equ	CAMERA_X,	0xffffa900

.equ	LAST_VALUE,	PATCH_RAM+28
.equ	LAST_FRAME,	PATCH_RAM+30
.equ	LAST_TABLE,	PATCH_RAM+32	| a long

	replace 00a502, 8		| per-line mode, plane A: fetch the camera's x, go and fill
	jmp	fill_a_lines

	.text
fill_a_lines:				| a0 is the table
	move.w	(CAMERA_X).w,d0
	neg.w	d0
	cmpi.w	#20,(STAGE).w
	bne.s	fill
	move.w	(FRAMES_DONE).w,d1
	subq.w	#1,d1
	cmp.w	(LAST_FRAME).w,d1
	bne.s	fill
	cmp.w	(LAST_VALUE).w,d0
	bne.s	fill
	cmpa.l	(LAST_TABLE).w,a0
	bne.s	fill
	addq.w	#1,(LAST_FRAME).w
	lea	0x380(a0),a0		| leave the registers and flags as the fill would have
	move.w	#-1,d1
	tst.w	d0
	rts
fill:	move.w	(FRAMES_DONE).w,(LAST_FRAME).w
	move.w	d0,(LAST_VALUE).w
	move.l	a0,(LAST_TABLE).w
	jmp	(0xa512).l		| the game's fill, after its own negate
