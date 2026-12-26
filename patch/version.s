| The patch's version on the title screen, under "(c) 1993 SEGA".
|
| The title's text lines are sprites, one 8 by 8 letter each, from a font the title loads
| into video memory (digits from tile 7B5, A to Z from 7BF, the period at 7FB). The routine
| at 01B8F0 draws the copyright line: it fills the list at A100 with one entry a letter
| (y, size and link, tile, x) through 01B908, which ends by handing the list to 00222C to
| be added to the frame's sprites. Every state of the title (the blinking prompt, the
| menu) ends there.
|
| Here 01B8F0 does the same, then draws "IMPROVEMENT PATCH V1.1" 16 lines lower, with its
| right end under the copyright line's. Spaces aren't given sprites, so the line is 20
| sprites, the most the video chip shows on one line at this width; nothing else is drawn
| on those lines. The game never puts more than eleven entries in the list at A100, so
| the line goes in two lists of ten.
|
| This only changes what the title screen shows. Nothing reads the list or the sprites
| back, and the registers left behind aren't used by what runs next (01B828 and 01ABC8
| set their own).

	.include "defs.inc"

.equ	LIST,	0xffffa100
.equ	ADD_SPRITES, 0x00222c
.equ	DRAW_LINE, 0x01b908
.equ	COPYRIGHT, 0x01b9ba		| the copyright line's eleven tile words
.equ	Y,	0x150			| 16 lines below the copyright line (0x140)
.equ	X,	0xe8			| 22 letters, ending where the copyright line ends

	replace 01b8f0, 24
	jmp	version_line

	.text
version_line:
	lea	(LIST).w,a0		| the copyright line, as the game draws it
	move.w	#0x140,d0
	moveq	#0,d1
	move.w	#0x140,d3
	lea	(COPYRIGHT).l,a2
	move.w	#10,d4
	jsr	(DRAW_LINE).l

	lea	version_text(pc),a2
	move.w	#X,d3
1:	lea	(LIST).w,a1		| a list of up to ten letters
	moveq	#9,d4
2:	move.w	(a2)+,d2
	cmpi.w	#-1,d2
	beq.s	4f
	tst.w	d2
	beq.s	3f			| a space: no sprite
	move.w	#Y,(a1)+
	clr.w	(a1)+
	move.w	d2,(a1)+
	move.w	d3,(a1)+
	addq.w	#8,d3
	dbra	d4,2b
	bsr.s	send
	bra.s	1b
3:	addq.w	#8,d3
	bra.s	2b
4:	cmpa.w	#LIST,a1		| the text ended with the list empty
	beq.s	5f
	bsr.s	send
5:	lea	(LIST).w,a0
	rts

send:	move.w	#-1,(a1)
	lea	(LIST).w,a0
	move.l	a2,-(sp)
	jsr	(ADD_SPRITES).l
	movea.l	(sp)+,a2
	rts

| Tile words as the game writes them: priority, palette 3, and the tile. 0 is a space.
.macro	letter c
	.word	0xe7bf + (\c - 'A')
.endm
version_text:
	letter 'I'
	letter 'M'
	letter 'P'
	letter 'R'
	letter 'O'
	letter 'V'
	letter 'E'
	letter 'M'
	letter 'E'
	letter 'N'
	letter 'T'
	.word	0
	letter 'P'
	letter 'A'
	letter 'T'
	letter 'C'
	letter 'H'
	.word	0
	letter 'V'
	.word	0xe7b6			| 1
	.word	0xe7fb			| .
	.word	0xe7b6			| 1
	.word	-1
