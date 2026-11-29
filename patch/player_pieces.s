| The players' sprites: their loop over pieces in two versions, flipped across or not.
|
| A player's picture is drawn by 002010, which writes one sprite table entry for each
| piece and lists where each piece's tiles are, for the tile transfers. Its loop handled
| every piece the general way: it tested whether the player is flipped top to bottom and
| jumped through A0 to the code for flipped left to right or not. That's the same answer
| for every piece of a player, four or five pieces each frame for each player.
|
| Here the loop is written twice, once not flipped and once flipped left to right, and the
| player chooses one once. A player flipped top to bottom, which no test has seen, and a
| sprite table that is already full both go to the game's own loop. The test of the
| position across also changes: one test of the position less one finds both the rare
| cases (0, and 0x200 and over) at once, where the game tested for each in turn. About 42
| cycles less a piece.
|
| The entries written are the same, byte for byte, and so is the list of tiles, and every
| register and flag on the way out, for both ways out (the list's end, and a full table).
|
| A piece is eight bytes: the tile word (its top bit marks the last piece), a long whose
| top byte is the size and whose low 24 bits are where the tiles are, and the offsets down
| and across. On the way in: D7 has the player's flip bits, D2 its first tile, D5 and D6
| its position, D4 the number of entries so far, A1 its layer, A2 the list of tiles,
| A3 the next entry and A4 the pieces.

	.include "defs.inc"

.equ	FULL,		0x50		| the sprite table holds 80
.equ	LAYER_END,	-0x41fa		| (a1): where the layer keeps its chain's end

	replace 002044, 6		| btst #11,d7 and the branch on it
	jmp	player_pieces

	.text

| One version of the loop. `across` says whether it is flipped left to right.
.macro loop across
1:	move.w	(a4)+,d3
	move.l	(a4)+,d0
	move.l	d0,(a2)+		| where this piece's tiles are
	swap	d0
	move.b	d4,d0
	move.w	d0,d4			| the size, above the count
	move.b	(a4)+,d0
	ext.w	d0
	add.w	d6,d0
	cmpi.w	#0x200,d0
	bcc.s	5f
2:	move.w	d0,(a3)+
	addq.b	#1,d4
	move.w	d4,(a3)+
	move.w	d3,d0
	andi.w	#0x1fff,d0
	eor.w	d7,d0
	add.w	d2,d0
	move.w	d0,(a3)+
	move.b	(a4)+,d0
	ext.w	d0
	.if	\across
	neg.w	d0
	move.b	-6(a4),d1
	add.w	d1,d1
	andi.w	#0x18,d1
	sub.w	d1,d0
	.endif
	add.w	d5,d0
	subq.w	#1,d0			| one test for both 0 and 0x200 and over
	cmpi.w	#0x1ff,d0
	bcc.s	6f
	addq.w	#1,d0
4:	move.w	d0,(a3)+
	add.w	d3,d3
	bcs.s	7f
	cmpi.b	#FULL,d4
	blt.s	1b
	rts				| the table is full: the game's loop left like this
5:	clr.w	d0			| too far up or down: at the top, out of sight
	bra.s	2b
6:	addq.w	#1,d0			| across is 0, or 0x200 and over
	cmpi.w	#0x200,d0
	bcs.s	3f
	clr.w	-6(a3)			| too far left or right: out of sight, and wrapped
	andi.w	#0x1ff,d0
	bne.s	4b
3:	addq.w	#1,d0			| 0 would hide the sprites after it
	bra.s	4b
7:	move.w	a3,LAYER_END(a1)
	rts
.endm

| A full table, or a player flipped top to bottom: the game's own loop, which starts by
| choosing its address for A0 from the flip left to right, as the replaced test did.
the_games:
	btst	#11,d7
	bne.s	1f
	jmp	(0x204a).l
1:	jmp	(0x2050).l

| D0 is used to test the flips, after the test for a full table. A player flipped top to
| bottom then goes to the game's loop with D0 changed, but that loop loads D0 from the
| first piece (002060) before it reads it: the table isn't full, so the first piece is
| always written.
player_pieces:
	cmpi.b	#FULL,d4
	bge.s	the_games
	move.w	d7,d0
	andi.w	#0x1800,d0
	bne.s	flipped
	movea.w	#0x20b6,a0		| the game's loop kept one of two addresses here
	loop	0
flipped:
	cmpi.w	#0x800,d0
	bne.w	the_games		| flipped top to bottom
	movea.w	#0x20a8,a0
	subi.w	#9,d5
	loop	1
