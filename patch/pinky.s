| Pinky Roader's two tables, moved fourteen long words at a time.
|
| The jungle's boss keeps two tables of 256 words, at FF9000 and FF9400. Every frame of
| the fight its handler moves both along by one word, up (05A940) or down (05A962), a word
| at a time: 255 turns of a loop at 46 cycles, about 11,700 cycles a frame.
|
| This moves the same bytes 56 at a time through fourteen registers. Each table is moved
| from the end the game's loop started at, so a stretch is always read before anything is
| written over it, and both tables end up exactly as the loop left them. The four address
| registers and the flags are left as the loop left them too.

	.include "defs.inc"

.equ	TABLE_1,	0xffff9000
.equ	TABLE_2,	0xffff9400
.equ	BYTES,		510		| 255 words move; one word is left where it was
.equ	STRETCH,	56		| fourteen long words

| ---- up: words 0-254 go to 1-255 ----

	replace 05a940, 6
	jmp	up

	.text
.macro up_table
	.set	at, BYTES - STRETCH
	.rept	BYTES / STRETCH			| 9 stretches, from the top down
	movem.l	at(a0),d0-d7/a1-a6
	movem.l	d0-d7/a1-a6,at+2(a0)
	.set	at, at - STRETCH
	.endr
	move.l	2(a0),4(a0)			| the six bytes left at the bottom
	move.w	(a0),2(a0)
.endm

up:	movem.l	d0-d7/a1-a6,-(sp)
	lea	(TABLE_1).w,a0
	up_table
	lea	(TABLE_2).w,a0
	up_table
	movem.l	(sp)+,d0-d7/a1-a6
	movea.w	#0x9002,a0			| where the game's loop left them
	movea.w	#0x9000,a1
	movea.w	#0x9402,a2
	movea.w	#0x9400,a3
	cmpa.w	#0x9000,a1
	rts

| ---- down: words 1-255 go to 0-254 ----

	replace 05a962, 6
	jmp	down

	.text
.macro down_table
	.set	at, 2
	.rept	BYTES / STRETCH			| 9 stretches, from the bottom up
	movem.l	at(a0),d0-d7/a1-a6
	movem.l	d0-d7/a1-a6,at-2(a0)
	.set	at, at + STRETCH
	.endr
	move.l	506(a0),504(a0)			| the six bytes left at the top
	move.w	510(a0),508(a0)
.endm

down:	movem.l	d0-d7/a1-a6,-(sp)
	lea	(TABLE_1).w,a0
	down_table
	lea	(TABLE_2).w,a0
	down_table
	movem.l	(sp)+,d0-d7/a1-a6
	movea.w	#0x91fe,a0
	movea.w	#0x9200,a1
	movea.w	#0x95fe,a2
	movea.w	#0x9600,a3
	cmpa.w	#0x9200,a1
	rts
