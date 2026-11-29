| Setting the pads' buttons to the player's choice, without the calls.
|
| Each frame, for each pad, the routine at 00311E moves the pressed A, B and C buttons to
| the bits that mean shoot, jump and the rest, in whatever order the player chose on the
| options screen (the choices are at (A3), 2(A3) and 4(A3)). It did each of the three as
| a call to a small routine at 003148 that tests one button and sets or clears one bit,
| with a long branch in it.
|
| Here the three are written out. Each clears the bit and then sets it again if the
| button is down, which leaves the same value as setting or clearing it once. D1, D2 and
| D3 are left as the game left them. Only the flags can differ, and the instruction after
| the call sets them again.

	.include "defs.inc"

.equ	FLAGS,	0xfffff705		| bit 6: the buttons are to be moved

	replace 00311e, 6		| btst #6,$f705.w
	jmp	pads

| One button: the button numbered by the byte at `choice`(a3) goes to bit `to` of D0.
.macro button to, choice
	move.b	#\to,d2
	.if	\choice
	move.b	\choice(a3),d3
	.else
	move.b	(a3),d3
	.endif
	bclr	d2,d0
	btst	d3,d1
	beq.s	1f
	bset	d2,d0
1:
.endm

	.text
pads:	btst	#6,(FLAGS).w
	beq.s	9f
	move.b	d0,d1
	button	6, 0
	button	4, 2
	button	5, 4
9:	rts
