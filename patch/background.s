| The background: build and send a row or column of tiles only when it's a new one.
|
| The game keeps a copy of each scrolling plane's tiles in RAM. While the camera has any
| speed at all it rebuilds the row or column of that copy just ahead of the camera from the
| stage's map, every frame, and sends a row or column to video memory, every frame. A new
| row comes into reach once every 8 or 16 pixels, so at walking speeds nearly all of that
| work writes what is already there (97% of it on the airship).
|
| Here the game's routine is given a memory. For each plane it keeps where the last row
| and the last column were built, and which row and column were last sent. A build or a
| transfer that would repeat the last one is skipped. The builders and the routines that
| queue the transfers are the game's own, unchanged, and are called with the same values
| in d0 and d1 as before.
|
| A skipped build has to be one that would have written exactly the bytes already in the
| copy. That holds as long as nothing else has written there since, so everything else
| that writes the copies either is known to write the same tiles or makes the patch forget:
|
|   - The other builder of the same plane. A column crosses every row and a row crosses
|     every column. When a column is built, the row last built is still good if the column
|     lies inside the stretch of map that row covered, since both then took the same tiles
|     from the same place in the map. If not, the row is forgotten. The same goes for a row
|     built across the last column.
|   - Blocks written into the map by objects and stage code (001AB8), a whole plane being
|     redrawn (0098AC, 009AD0), and the menu screens' own background routine (00A2FE):
|     each forgets everything.
|
|   - The loader (002506). In the time each frame leaves over it unpacks graphics, and
|     sometimes map data, for what's coming, and a row built from the map while it's
|     halfway through isn't the row the finished map gives. So the patch notes when the
|     loader starts a job, and from then until the first frame after the loader is done,
|     everything is forgotten every frame and the game rebuilds as it always did. (The
|     whole-game test caught this in the jungle, over the pyramid: one tile of one row,
|     built before a load ended and not built again.)
|
| A skipped transfer has to be one that would have sent what video memory already holds.
| The row or column sent last is forgotten whenever anything is built in that plane's
| copy, by everything in the list above, and by blocks that stage code sends straight to
| video memory without changing the copy (001AB0). The airship's propellers are drawn
| that way, and the game's repeated row transfer writes over them where it crosses them.

	.include "defs.inc"

| The game's own.
.equ	STAGE,		0xffffa204	| stage times 4; 8 is the airship
.equ	AIRSHIP_CLIMB,	0xffffa98e	| nonzero while the airship's deck is the map
.equ	A_X,		0xffffa920	| plane A: where it's drawn from, x and y
.equ	A_Y,		0xffffa924
.equ	B_X,		0xffffa928	| plane B
.equ	B_Y,		0xffffa92c
.equ	A_SPEED_X,	0xffffa930
.equ	A_SPEED_Y,	0xffffa934
.equ	B_SPEED_X,	0xffffa938
.equ	B_SPEED_Y,	0xffffa93c
.equ	A_MODE,		0xffffa95a	| bit 2 no rows, bit 3 no columns, 4 two columns, 5 two rows
.equ	B_MODE,		0xffffa95b

.equ	BUILD_A_ROW,	0x9c02
.equ	BUILD_A_ROW_AIRSHIP, 0x9ca6
.equ	BUILD_A_COLUMN,	0x9e30
.equ	BUILD_B_ROW,	0xa130
.equ	BUILD_B_COLUMN,	0xa1f8
.equ	SEND_A_ROW,	0x9d4a
.equ	SEND_A_ROW_AIRSHIP, 0x9dbc
.equ	SEND_A_COLUMN,	0x9efc
.equ	SEND_B_ROW,	0xa1c8
.equ	SEND_B_COLUMN,	0xa2aa

| What the patch remembers. Each is the d0 and d1 a routine was last called with, cut
| down to the bits its result depends on. FFFF in the first word means nothing is
| remembered; no real value has bit 0 set.
.equ	A_ROW,		PATCH_RAM+0	| x, y of the row last built
.equ	A_COLUMN,	PATCH_RAM+4
.equ	A_ROW_SENT,	PATCH_RAM+8	| y of the row last sent (one word)
.equ	A_COLUMN_SENT,	PATCH_RAM+10	| x, y
.equ	B_ROW,		PATCH_RAM+14
.equ	B_COLUMN,	PATCH_RAM+18
.equ	B_ROW_SENT,	PATCH_RAM+22	| one word
.equ	B_COLUMN_SENT,	PATCH_RAM+24	| x, y
.equ	MEMORY_LONGS,	7
.equ	LOADED,		PATCH_RAM+36	| a byte: the loader has run a job since the memory was good
.equ	LOADER_JOB,	0xfffff720	| the game's: the job the loader is on, 0 if none

| Build at d0, d1 unless that is what was built last. xmask and ymask are the bits of d0
| and d1 the builder's result depends on. kind is `row` or `column`; other is the memory
| of the other kind for this plane, and reach is how many pixels of map a column covers
| downward (a row always covers 512 across). d0 and d1 come back as they were.
.macro build xmask, ymask, flag, mine, builder, kind, other, reach, sent_row, sent_column
	move.w	d0,d2
	andi.w	#\xmask,d2
	.if \flag
	addq.w	#\flag,d2
	.endif
	move.w	d1,d3
	andi.w	#\ymask,d3
	cmp.w	(\mine).w,d2
	bne.s	1f
	cmp.w	(\mine+2).w,d3
	beq.s	4f			| the same as last time: nothing to do
1:	move.w	d2,(\mine).w
	move.w	d3,(\mine+2).w
	.ifc \kind,column
	move.w	(\other).w,d4		| the last row's left edge
	andi.w	#0xffe0,d4
	sub.w	d4,d2
	cmpi.w	#0x200,d2		| is this column within the row's 512 pixels,
	bcc.s	2f
	move.w	(\other+2).w,d4
	sub.w	d3,d4
	cmpi.w	#\reach,d4		| and the row within this column's reach?
	bcs.s	3f
	.else
	andi.w	#0xffe0,d2		| this row's left edge
	move.w	(\other).w,d4
	andi.w	#0xfff8,d4
	sub.w	d2,d4
	cmpi.w	#0x200,d4		| is the last column within this row's 512 pixels,
	bcc.s	2f
	sub.w	(\other+2).w,d3
	cmpi.w	#\reach,d3		| and this row within the column's reach?
	bcs.s	3f
	.endif
2:	move.w	#-1,(\other).w		| no: it may have been written over
3:	moveq	#-1,d4
	move.w	d4,(\sent_row).w
	move.w	d4,(\sent_column).w
	move.w	d0,-(sp)
	move.w	d1,-(sp)
	jsr	(\builder).l
	move.w	(sp)+,d1
	move.w	(sp)+,d0
4:
.endm

| Send the column at d0, d1 unless it was the last one sent.
.macro send_column mode_bit, mine, sender
	move.w	d0,d2
	andi.w	#0xfff8,d2
	.if \mode_bit
	btst	#\mode_bit,(A_MODE).w
	beq.s	1f
	addq.w	#2,d2
1:
	.endif
	move.w	d1,d3
	andi.w	#0xffe0,d3
	cmp.w	(\mine).w,d2
	bne.s	2f
	cmp.w	(\mine+2).w,d3
	beq.s	3f
2:	move.w	d2,(\mine).w
	move.w	d3,(\mine+2).w
	jsr	(\sender).l
3:
.endm

| ---- the hooks ----

	replace 00a382, 10		| the rest of 00A37A, after the scroll tables
	jmp	draw

	replace 00a2fe, 8		| the menu screens' version: two calls
	jsr	menu

	replace 0098ac, 6		| redraw all of plane A: its first instruction
	jmp	redraw_a

	replace 009ad0, 6		| redraw all of plane B
	jmp	redraw_b

	replace 001ab8, 8		| write a block into the map: its first two instructions
	jmp	poke

	replace 001ab0, 8		| write a block to video memory only: both instructions
	jmp	poke_video

	replace 00251a, 6		| the loader: run a job, and fetch the next
	jmp	job

| ---- the new code ----

	.text

job:	st	(LOADED).w
	jsr	(a3)
	jsr	(0x2478).l
	jmp	(0x2520).l

menu:	bsr.w	forget
	jsr	(0xa434).l
	jmp	(0xa53e).l

redraw_a:
	bsr.w	forget
	lea	(0xffff7000).l,a0
	jmp	(0x98b2).l

redraw_b:
	bsr.w	forget
	lea	(0xffff7400).l,a0
	jmp	(0x9ad6).l

poke:	bsr.w	forget
	movem.l	d0-d2/a0-a1,-(sp)
	cmpi.w	#0xe000,d1
	jmp	(0x1ac0).l		| its bcc

| A block sent straight to video memory doesn't change the copy, so nothing built is out
| of date. But the game's row and column transfers, repeated every frame, would write
| over the block wherever they cross it, so the next ones have to be sent as before.
poke_video:
	move.l	#-1,(A_ROW_SENT).w	| and the first word of A_COLUMN_SENT
	move.l	#-1,(B_ROW_SENT).w	| and the first word of B_COLUMN_SENT
	movem.l	d0-d2/a0-a1,-(sp)
	jmp	(0x1afc).l

forget:	move.l	#-1,(PATCH_RAM+0).w
	move.l	#-1,(PATCH_RAM+4).w
	move.l	#-1,(PATCH_RAM+8).w
	move.l	#-1,(PATCH_RAM+12).w
	move.l	#-1,(PATCH_RAM+16).w
	move.l	#-1,(PATCH_RAM+20).w
	move.l	#-1,(PATCH_RAM+24).w
	rts

draw:	tst.b	(LOADED).w
	beq.s	1f
	bsr.w	forget
	tst.w	(LOADER_JOB).w		| still at it? Then forget again next frame.
	bne.s	1f
	clr.b	(LOADED).w
1:
| Plane B's columns, as 00A418 did.
	btst	#3,(B_MODE).w
	bne	b_rows
	tst.l	(B_SPEED_X).w
	beq	b_rows
	move.w	(B_X).w,d0
	move.w	(B_Y).w,d1
	tst.w	(B_SPEED_X).w
	bmi.s	b_left
	addi.w	#0x180,d0
	bra.s	b_column
b_left:	subi.w	#0x60,d0
b_column:
	build	0xfff8, 0xffe0, 0, B_COLUMN, BUILD_B_COLUMN, column, B_ROW, 0x100, B_ROW_SENT, B_COLUMN_SENT
	send_column 0, B_COLUMN_SENT, SEND_B_COLUMN

| Plane B's rows, as 00A3FC did.
b_rows:	btst	#2,(B_MODE).w
	bne	a_plane
	tst.l	(B_SPEED_Y).w
	beq	a_plane
	move.w	(B_X).w,d0
	move.w	(B_Y).w,d1
	subi.w	#0x60,d0
	tst.w	(B_SPEED_Y).w
	bmi.s	b_row
	addi.w	#0xe0,d1
b_row:
	build	0xffe0, 0xfff8, 0, B_ROW, BUILD_B_ROW, row, B_COLUMN, 0x100, B_ROW_SENT, B_COLUMN_SENT
	move.w	d1,d2
	andi.w	#0xfff8,d2
	cmp.w	(B_ROW_SENT).w,d2
	beq	a_plane
	move.w	d2,(B_ROW_SENT).w
	jsr	(SEND_B_ROW).l

a_plane:
	cmpi.w	#8,(STAGE).w
	bne.s	a_columns
	tst.w	(AIRSHIP_CLIMB).w
	bne.w	airship

| Plane A's columns, as 00A3B8 did.
a_columns:
	btst	#3,(A_MODE).w
	bne	a_rows
	tst.l	(A_SPEED_X).w
	beq	a_rows
	move.w	(A_X).w,d0
	move.w	(A_Y).w,d1
	subi.w	#0x80,d1
	tst.w	(A_SPEED_X).w
	bmi.s	a_left
	addi.w	#0x180,d0
	bra.s	a_column
a_left:	subi.w	#0x60,d0
a_column:
	build	0xfff0, 0xffe0, 0, A_COLUMN, BUILD_A_COLUMN, column, A_ROW, 0x200, A_ROW_SENT, A_COLUMN_SENT
	send_column 4, A_COLUMN_SENT, SEND_A_COLUMN

| Plane A's rows, as 00A39C did. The row built is 128 pixels beyond the row sent.
a_rows:	btst	#2,(A_MODE).w
	bne	done
	tst.l	(A_SPEED_Y).w
	beq	done
	move.w	(A_X).w,d0
	move.w	(A_Y).w,d1
	subi.w	#0x60,d0
	tst.w	(A_SPEED_Y).w
	bmi.s	a_up
	addi.w	#0x160,d1
	bra.s	a_row
a_up:	subi.w	#0x80,d1
a_row:
	build	0xffe0, 0xfff0, 0, A_ROW, BUILD_A_ROW, row, A_COLUMN, 0x200, A_ROW_SENT, A_COLUMN_SENT
	move.w	(A_Y).w,d1
	tst.w	(A_SPEED_Y).w
	bmi.s	a_top
	addi.w	#0xe0,d1
a_top:	move.w	d1,d2
	andi.w	#0xfff8,d2
	btst	#5,(A_MODE).w
	beq.s	a_one
	addq.w	#2,d2
a_one:	cmp.w	(A_ROW_SENT).w,d2
	beq	done
	move.w	d2,(A_ROW_SENT).w
	jmp	(SEND_A_ROW).l
done:	rts

| The airship's deck, as 00A3D4 did: rows only, 352 pixels wide, sent as 32 tiles.
airship:
	btst	#2,(A_MODE).w
	bne	done
	tst.l	(A_SPEED_Y).w
	beq	done
	move.w	(A_X).w,d0
	move.w	(A_Y).w,d1
	addi.w	#0x40,d0
	tst.w	(A_SPEED_Y).w
	bmi.s	s_up
	addi.w	#0x160,d1
	bra.s	s_row
s_up:	subi.w	#0x80,d1
s_row:
	build	0xffe0, 0xfff0, 2, A_ROW, BUILD_A_ROW_AIRSHIP, row, A_COLUMN, 0x200, A_ROW_SENT, A_COLUMN_SENT
	move.w	(A_Y).w,d1
	tst.w	(A_SPEED_Y).w
	bmi.s	s_top
	addi.w	#0xe0,d1
s_top:	move.w	d1,d2
	andi.w	#0xfff8,d2
	addq.w	#4,d2
	cmp.w	(A_ROW_SENT).w,d2
	beq	done
	move.w	d2,(A_ROW_SENT).w
	jmp	(SEND_A_ROW_AIRSHIP).l
