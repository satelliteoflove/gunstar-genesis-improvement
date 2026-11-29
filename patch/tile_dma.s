| Tile transfers: the command for each one built with fewer shifts.
|
| When a player's picture changes, its new tiles are sent to video memory, one transfer
| for each piece, four or five at a time. 001B86 builds each transfer's command in the
| queue: eight words for the video chip, which carry the length and the source a byte at
| a time beside a fixed byte ($93 and $94 for the length, $95 to $97 for the source).
| It made each word in a register and shifted the length and the source along by eight
| bits between them, which on the 68000 costs two cycles a bit: about 310 cycles a
| transfer, and the call and return 36 more.
|
| Here the fixed bytes are written as whole longs and the moving bytes are dropped in
| between them with `movep`, which writes a register's bytes to every other byte of
| memory. The routine is the same length as before and stays where it was, so its other
| callers get it too, and the loops that send the players' tiles (001D08) and those of
| the record at A800 (001D7A) have their own copy in place of the call. About 60 cycles
| less a transfer, and 96 less in those two loops.
|
| The queue holds the same eight words, and every register and flag is left as the
| game's routine left them: D0 moved on past the tiles, D1 the top of the source, D7 the
| last word, A0 the queue's new end and A1 past the tiles' length. The game's last shift
| left the X flag holding bit 7 of the source's middle byte, and `add.w d1,d1` puts the
| same bit there.
|
| On the way in: D0 is where the tiles go in video memory, A0 the queue's end (it grows
| down) and A1 the tiles, which start with their length in bytes. The top byte of A1 is
| the piece's size, which the source mustn't include.

	.include "defs.inc"

| One command. Its words, from the lowest address: $97 and the source's top byte, $96
| and its middle byte, $95 and its low byte, $8F02 (step by 2), $94 and the length's top
| byte, $93 and its low byte, then the two words of the address in video memory.
.macro command
	move.w	(a1)+,d1		| the length in bytes
	move.w	d0,d7			| the address's top two bits, and "transfer"
	rol.w	#2,d7
	andi.w	#3,d7
	ori.w	#0x80,d7
	move.w	d7,-(a0)
	move.w	d0,d7			| the rest of the address, and "write video memory"
	andi.w	#0x3fff,d7
	ori.w	#0x4000,d7
	move.w	d7,-(a0)
	add.w	d1,d0			| the next transfer's address
	lsr.w	#1,d1			| the length in words
	move.l	#0x94009300,-(a0)
	movep.w	d1,1(a0)
	move.l	#0x95008f02,-(a0)
	move.l	#0x97009600,-(a0)
	move.l	a1,d1			| the source, in words
	andi.l	#0xffffff,d1
	lsr.l	#1,d1
	movep.w	d1,3(a0)		| its middle and low bytes
	add.w	d1,d1			| X: bit 7 of the middle byte, as the game's last shift left it
	clr.w	d1
	swap	d1			| the top byte, as the game left D1
	move.w	#0x9700,d7
	move.b	d1,d7
	move.w	d7,(a0)
.endm

	replace 001b86, 94		| the whole routine
	command
	rts

| The players' loop: one transfer for each tile source listed (A4 up to A2).
	replace 001d08, 12		| movea.l (a4)+,a1, jsr $1b86, cmpa.w a4,a2 and bhi.b
	jmp	player_tiles

| The same loop for the record at A800.
	replace 001d7a, 12
	jmp	record_tiles

	.text
player_tiles:
	movea.l	(a4)+,a1
	command
	cmpa.w	a4,a2
	bhi.s	player_tiles
	jmp	(0x1d14).l

record_tiles:
	movea.l	(a4)+,a1
	command
	cmpa.w	a4,a2
	bhi.s	record_tiles
	jmp	(0x1d86).l
