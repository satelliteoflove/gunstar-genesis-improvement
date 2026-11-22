| The sound driver: don't write the YM2612 what it already holds.
|
| A write to the sound chip costs about 250 cycles, most of it waiting for the chip, and
| each group of writes first has to take the bus from the Z80. Most of the driver's writes
| change nothing. A track with vibrato switched on has its frequency worked out and
| written on every tick, though it changes on few of them. And the weapon's sound effect
| restarts every few frames, each time loading its instrument into the channel again:
| 26 writes, about 7,100 cycles.
|
| The patch keeps a copy of what every register of the chip was last given. Every write
| the driver makes goes through one of two routines (066356 for the chip's first half,
| 066380 for its second), and each now records the value on its way. Nothing else on the
| 68000 writes the chip, and the Z80 only writes the sample channel's two registers. With
| that copy:
|
|   - a frequency (065904) is written only if it differs from the channel's last;
|   - an instrument (0687C2) is loaded only if any of its 26 values differs from what
|     the channel holds.
|
| When nothing is to be written, the bus isn't asked for either.
|
| The copy can't be trusted for a register until the driver has written it, and the chip
| forgets everything when the driver restarts the Z80 (06627C), so there's a flag for each
| channel's frequency and for each channel's instrument, cleared there. A frequency sets
| its flag when it's written. An instrument sets its flag when it's loaded in full.
|
| A frequency is two registers, and the first is only held by the chip until the second
| arrives, so the pair is always skipped or written whole.
|
| This depends on sample_end.s. In the original game a sample ending could put a 0 in
| a register behind the driver's back, and the driver's repeated writes were what put it
| right. With that fixed, nothing but the driver's own writes changes these registers.

	.include "defs.inc"

| The patch's own RAM. FFE800-FFEBFF is never touched by the game.
.equ	COPY_1,		0xffffe800	| the chip's first half, by register number
.equ	COPY_2,		0xffffe900	| its second half
.equ	FREQUENCY_KNOWN, 0xffffea00	| by channel as the driver numbers them: 0-2 and 4-6
.equ	VOICE_KNOWN,	0xffffea08

.equ	YM,		0xa04000
.equ	Z80_BUS,	0xa11100
.equ	TAKE_BUS,	0x6639e		| the driver's own

| ---- every write: note the value ----

	replace 06635a, 6		| first half: d0 = register, d1 = value
	jmp	write_1

	replace 066380, 6		| second half
	jmp	write_2

	.text
write_1:
	move.w	d0,-(sp)
	andi.w	#0xff,d0
	lea	(COPY_1).w,a0
	move.b	d1,(a0,d0.w)
	move.w	(sp)+,d0
	lea	(YM).l,a0
	jmp	(0x66360).l

write_2:
	move.w	d0,-(sp)
	andi.w	#0xff,d0
	lea	(COPY_2).w,a0
	move.b	d1,(a0,d0.w)
	move.w	(sp)+,d0
	lea	(YM).l,a0
	jmp	(0x66386).l

| ---- the chip is reset ----

	replace 06627c, 8		| its first instruction
	jmp	restart

	.text
restart:
	clr.l	(FREQUENCY_KNOWN).w
	clr.l	(FREQUENCY_KNOWN+4).w
	clr.l	(VOICE_KNOWN).w
	clr.l	(VOICE_KNOWN+4).w
	move.w	#0x100,(Z80_BUS).l
	jmp	(0x66284).l

| ---- a frequency ----
| d6 is the frequency and a5 the track; byte 1 of the track is its channel.

	replace 06590a, 8		| d1 = the high byte, d0 = register A4
	jmp	frequency

	.text
frequency:
	clr.w	d1
	move.b	1(a5),d1
	lea	(FREQUENCY_KNOWN).w,a0
	tst.b	(a0,d1.w)
	beq.s	f_new
	lea	(COPY_1+0xa0).w,a0	| the copy of A0 for channel 0
	btst	#2,d1
	beq.s	1f
	lea	(COPY_2+0xa0-4).w,a0
1:	adda.w	d1,a0			| the copy of this channel's A0; its A4 is 4 on
	cmp.b	(a0),d6
	bne.s	f_write
	move.w	d6,d1
	lsr.w	#8,d1
	cmp.b	4(a0),d1
	bne.s	f_high
| The chip has this frequency already. Leave the registers and flags as two writes would.
	move.b	#0xa0,d0
	btst	#2,1(a5)
	bne.s	2f
	add.b	1(a5),d0
	bra.s	3f
2:	move.b	1(a5),d2
	bclr	#2,d2
	add.b	d2,d0
3:	move.w	d6,d1
	andi.w	#0xff,d1
	lea	(YM).l,a0
	cmp.w	d0,d0
	rts
f_new:	st	(a0,d1.w)
f_write:
	move.w	d6,d1
	lsr.w	#8,d1
f_high:	move.b	#0xa4,d0
	jmp	(0x65912).l		| take the bus and write both

| ---- an instrument ----
| a1 is the instrument: one byte for register B0, twenty for the operators' registers,
| four output levels, to which the track's volume (byte 9) is added for the operators the
| algorithm sends to the output. Register B4 comes from byte 27 of the track.

	replace 0687c2, 6		| take the bus, fetch the first byte
	jmp	voice

	.text
voice:	move.l	a1,-(sp)
	moveq	#0,d5
	move.b	1(a5),d5
	lea	(VOICE_KNOWN).w,a0
	tst.b	(a0,d5.w)
	beq.w	v_new
	lea	(COPY_1).w,a0
	bclr	#2,d5
	beq.s	1f
	lea	(COPY_2).w,a0
1:	adda.w	d5,a0			| a0 + a register's number = this channel's copy of it
	move.b	(a1)+,d1
	cmp.b	0xb0(a0),d1
	bne.w	v_load
	.irp	register, 0x30,0x38,0x34,0x3c, 0x50,0x58,0x54,0x5c, 0x60,0x68,0x64,0x6c, 0x70,0x78,0x74,0x7c, 0x80,0x88,0x84,0x8c
	move.b	(a1)+,d1
	cmp.b	\register(a0),d1
	bne.w	v_load
	.endr
	movea.l	(sp),a2
	clr.w	d4
	move.b	(a2),d4
	andi.w	#7,d4
	lea	(0x6881e).l,a2		| which operators take the volume, by algorithm
	move.b	(a2,d4.w),d4
	move.b	9(a5),d3
	.irp	register, 0x40,0x48,0x44,0x4c
	move.b	(a1)+,d1
	lsr.b	#1,d4
	bcc.s	2f
	add.b	d3,d1
2:	cmp.b	\register(a0),d1
	bne.w	v_load
	.endr
	move.b	0x27(a5),d1
	cmp.b	0xb4(a0),d1
	bne.w	v_load
| The channel holds this instrument already. Do what the load does apart from writing,
| and leave the registers and flags as it would.
	movea.l	(sp)+,a2
	move.b	(a2),0x25(a5)
	move.b	#0xb4,d0
	btst	#2,1(a5)
	bne.s	3f
	add.b	1(a5),d0
	bra.s	4f
3:	move.b	1(a5),d2
	bclr	#2,d2
	add.b	d2,d0
4:	move.l	#0xffff,d3
	move.b	9(a5),d3
	move.l	#0xffff,d5
	lea	(0x6889e+24).l,a2
	lea	(YM).l,a0
	sub.w	d4,d4
	rts
v_new:	st	(a0,d5.w)		| it will be known once this load is done
v_load:	movea.l	(sp)+,a1
	jsr	(TAKE_BUS).l
	move.b	(a1)+,d1
	jmp	(0x687c8).l		| the load, from its second instruction
