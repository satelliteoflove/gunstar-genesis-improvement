| The boss rush's core: its chain of spheres and its floor.
|
| The core in the boss rush room swings a chain of ten spheres. The chain's head (the
| object whose handler is 055480) keeps a history of where it has been: four lists of 160
| entries side by side at FF9800 (across, down, which picture, and a byte of flags), and
| each sphere takes its place from an entry further back. Every frame the head moves each
| list along by one entry to make room for the newest, an entry at a time in two loops:
| 12,100 cycles, a tenth of a frame.
|
| Here the three lists of words are moved as one block, 28 words at a time through the
| registers, and the two entries that the block's move carries over from the end of one
| list into the start of the next are put back as they were. The list of bytes is moved
| eight at a time with movep, which reads and writes every other byte. About 5,700 cycles.
|
| The same boss sets the floor's line scroll each frame (0543DE): 64 lines stepping by a
| fraction, written a line at a time through two moving pointers, then 47 lines all the
| same. Here the step is added as two words with the carry between them, which saves the
| two swaps a line, and every line is written at its own offset from one pointer. About
| 2,300 cycles in place of 4,700.
|
| And it redraws its own middle every frame (05424A): eight blocks of four cells by four,
| each cell row a transfer of four words to video memory, so 32 transfers. Each block went
| through a routine of the boss's (054280) to the game's general one for queuing a block
| (001AB0), which works the first transfer's seven register writes out with long shifts and
| makes the other three by copying the one before and adding to it in memory: 8,900 cycles
| a frame to queue 256 bytes. Here the 32 are written straight into the queue from
| registers; the places in video memory are always the same, so they are constants. About
| 3,400 cycles. The queue ends up holding the same words in the same order.
|
| All three leave memory and the registers as the game's code did: the pointers and D7 end
| on the values its loops ended on, the registers borrowed are put back, and the flags are
| the ones its last instructions left (the history's code changes none that the game's
| next instruction doesn't set; the floor's ends on the same shift and the same last move;
| the middle's ends on the same last addition).

	.include "defs.inc"

.equ	HISTORY,	0x9800		| 3 lists of 160 words, then one of 160 bytes
.equ	FLAGS,		0x9bc0
.equ	FLOOR,		0xe602		| the line scroll table's entry the floor's first loop starts on
.equ	QUEUE,		0xfffff70c	| where the queue of transfers has got to; it grows downward
.equ	PICTURES,	0x542ac		| eight lists of eight pictures for the middle, one list for each step of its turning
.equ	STILL,		0xffff4000	| the picture every block gets in the states that don't take from a list

	replace 055640, 56		| the two loops that move the history along
	jmp	move_history

	replace 0543de, 86		| the floor's three loops
	jmp	floor_scroll

	replace 05424a, 54		| the loop that queues the middle's eight blocks
	jmp	queue_middle

	.text
move_history:
	movem.l	d0-d7/a4-a6,-(sp)
	movea.w	#HISTORY,a0

	| Words 0 to 478 of the block each go up one place, from the top down.
	move.w	0x3bc(a0),0x3be(a0)
	move.l	0x3b8(a0),0x3ba(a0)
	.set	at, 16*56
	.rept	17
	movem.l	at(a0),d0-d7/a1-a6
	movem.l	d0-d7/a1-a6,at+2(a0)
	.set	at, at-56
	.endr
	| The second and third lists' first entries stay as they were until the game sets them.
	move.w	0x142(a0),0x140(a0)
	move.w	0x282(a0),0x280(a0)

	| Bytes 0 to 158 each go up one place: the top seven, then eight at a time.
	movea.w	#FLAGS,a1
	movep.l	152(a1),d0		| 152, 154, 156, 158
	movep.w	153(a1),d1		| 153, 155
	move.b	157(a1),158(a1)
	movep.l	d0,153(a1)
	movep.w	d1,154(a1)
	.set	at, 18*8
	.rept	19
	movep.l	at(a1),d0
	movep.l	at+1(a1),d1
	movep.l	d0,at+1(a1)
	movep.l	d1,at+2(a1)
	.set	at, at-8
	.endr

	movem.l	(sp)+,d0-d7/a4-a6
	move.w	#-1,d7			| where the game's loops left things
	movea.w	#0x9a80,a0
	movea.w	#0x9a82,a2
	movea.w	#0x9bc1,a3
	jmp	(0x55678).l

floor_scroll:
	movem.l	d2-d4,-(sp)
	movea.w	#FLOOR,a0
	move.l	0x48(a5),d1		| the step: a whole part and a fraction
	move.w	d1,d3
	move.l	d1,d4
	swap	d4
	moveq	#0,d0			| the whole part of the running total
	moveq	#0,d2			| and its fraction
	.set	at, 0
	.rept	41			| a line below and its mirror above
	add.w	d3,d2
	addx.w	d4,d0
	move.w	d0,at(a0)
	move.w	d0,-0x100-at(a0)
	.set	at, at+4
	.endr
	.rept	23			| the rest of the lines below
	add.w	d3,d2
	addx.w	d4,d0
	move.w	d0,at(a0)
	.set	at, at+4
	.endr
	movem.l	(sp)+,d2-d4
	move.w	#-1,d7
	movea.w	#0xe45e,a1
	move.l	0x50(a5),d0
	asl.l	#5,d0
	swap	d0
	.set	at, 0xe506-FLOOR
	.rept	47			| the other layer's lines, all the same
	move.w	d0,at(a0)
	.set	at, at+4
	.endr
	lea	0xe5c2-FLOOR(a0),a0
	rts

| One block: four transfers of four words, each 0x80 further on in video memory (a cell
| row down) and eight bytes further on in the picture. A transfer is eight words in the
| queue, written from the last to the first: 0083 and the place (the command that starts
| it), the source's three bytes (registers 95, 96, 97), 8F02 (step by two), and 9400 9304
| (four words long).
.macro	block place
	move.l	(a4)+,d0		| the picture's address
	move.l	d0,d7
	andi.l	#0xffffff,d7
	lsr.l	#1,d7			| DMA counts in words
	move.w	#0x9500,d2
	move.b	d7,d2
	move.w	#0x9600,d3
	move.w	d7,-(sp)
	move.b	(sp)+,d3		| the middle byte
	swap	d7
	move.w	#0x9700,d4
	move.b	d7,d4
	.set	row, 0
	.rept	4
	.if	row
	addq.b	#4,d2			| four words on, carrying as the game's routine does
	bcc.s	1f
	addq.b	#1,d3
	bcc.s	1f
	addq.b	#1,d4
1:
	.endif
	move.w	d6,-(a1)
	move.w	#0x4000+((\place)&0xfff)+row*0x80,-(a1)
	move.w	d2,-(a1)
	move.w	d3,-(a1)
	move.w	d4,-(a1)
	move.w	a3,-(a1)
	move.l	a2,-(a1)
	.set	row, row+1
	.endr
.endm

queue_middle:
	movem.l	d2-d7/a1-a4,-(sp)
	movea.l	#PICTURES,a0
	move.l	0x50(a5),d0
	asl.l	#3,d0
	swap	d0
	andi.w	#0x1c,d0
	movea.l	(a0,d0.w),a0		| this step's list of pictures
	| The game takes each block's picture from the list in state CC and in the states
	| below C4, and otherwise gives every block the same one.
	movea.l	a0,a4
	cmpi.w	#0xcc,4(a5)
	beq.s	1f
	cmpi.w	#0xc4,4(a5)
	bmi.s	1f
	lea	stills(pc),a4
1:	movea.w	(QUEUE).w,a1
	move.w	#0x83,d6
	movea.w	#0x8f02,a3
	movea.l	#0x94009304,a2
	block	0xc220
	block	0xc228
	block	0xc420
	block	0xc428
	block	0xc620
	block	0xc628
	block	0xc820
	block	0xc828
	move.w	a1,(QUEUE).w
	lea	stills+32(pc),a1
	cmpa.l	a1,a4			| if the pictures came from the list, the game's pointer has moved along it
	beq.s	1f
	movea.l	a4,a0
1:	movem.l	(sp)+,d2-d7/a1-a4
	move.w	#-1,d7
	move.l	#0xc828,d1
	addi.l	#0x1f8,d1		| the game's last addition, for its flags
	rts

stills:	.rept	8
	.long	STILL
	.endr
