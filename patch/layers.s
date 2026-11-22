| The sprite layers: emptied and joined without loops.
|
| Sprites are sorted into 64 layers, each a chain of sprite table entries. Every frame the
| game empties all 64 (001E6E) before the objects add their sprites, and afterwards joins
| the chains end to end in layer order (001EA2). Both were loops over all 64 layers, though
| a busy frame uses about ten: 26 cycles a layer to empty, and 36 to find a layer empty
| when joining.
|
| Both are written out here 64 times, without the loop counter and the stepping pointer:
| 16 cycles a layer to empty, 22 to pass an empty layer when joining and 44 to join a
| used one (it was 54). Every byte written is the same, in the same order, and the
| registers are left as the loops left them.

	.include "defs.inc"

.equ	LAYERS,		0xffffbe04	| 64 layers of two words: the chain's last entry, and
.equ	COUNT,		64		| the address its next sprite's link byte goes at
.equ	FIRST_VALUE,	0x0000be0a	| an empty layer's two words, for the first layer

| ---- empty ----

	replace 001e6e, 6		| moveq #$3f,d2 and lea $be04.w,a0
	jmp	empty

	.text
empty:	lea	(LAYERS).w,a0
	move.l	#FIRST_VALUE,d0
	.rept	COUNT
	move.l	d0,(a0)+
	addq.w	#4,d0
	.endr
	move.l	#0xffff,d2		| the loop's counter when it ran out
	jmp	(0x1e82).l

| ---- join ----

	replace 001eae, 6		| moveq #$3f,d2 and movea.w #$be04,a0
	jmp	join

	.text
join:	movea.w	#0xbe04,a0
	move.w	(0xfffff756).w,d0	| the first entry to use, as the game works it out
	bne.s	1f
	moveq	#1,d0
1:	asl.w	#3,d0
	addi.w	#0xe000,d0
	movea.w	d0,a1
	.set	layer, 0
	.rept	COUNT
	move.w	layer(a0),d0
	beq.s	2f
	move.b	d0,-5(a1)		| link the chain so far to this layer's first sprite
	movea.w	layer+2(a0),a1
2:
	.set	layer, layer + 4
	.endr
	lea	COUNT*4(a0),a0
	move.l	#0xffff,d2
	jmp	(0x1ed6).l
