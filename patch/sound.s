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
|   - of an instrument's 26 values (0687C2), only those that differ from what the
|     channel holds are written. Often that's none. When a sound effect has changed
|     its own volume since it last started, it's the output levels alone;
|   - a track that moves its sound from side to side (065A5A) writes the channel's
|     stereo register on every step, mostly with the value it has. Those are skipped.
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
|
| Further down, three things that only make the driver's own bookkeeping cheaper, writing
| exactly what it wrote before in the same order: the walk over the tracks is written out
| track by track, without the eight tracks that can never play; a tick with no new note
| is written straight through, testing before it calls; and a step of the automatic
| panning is written out with its check of the copy.

	.include "defs.inc"

| The patch's own RAM. FFE800-FFEBFF is never touched by the game.
.equ	COPY_1,		0xffffe800	| the chip's first half, by register number
.equ	COPY_2,		0xffffe900	| its second half
.equ	FREQUENCY_KNOWN, 0xffffea00	| by channel as the driver numbers them: 0-2 and 4-6
.equ	VOICE_KNOWN,	0xffffea08

.equ	YM,		0xa04000
.equ	Z80_BUS,	0xa11100
.equ	TAKE_BUS,	0x6639e		| the driver's own
.equ	WRITE,		0x6634e		| the driver's: register d0 of this track's channel = d1

| ---- every write: note the value ----

	replace 06635a, 6		| first half: d0 = register, d1 = value
	jmp	write_1

	replace 066380, 6		| second half
	jmp	write_2

| The copy's address is built on the stack: its high byte is the copy's page, its low byte
| the register's number, and movea.w makes it a RAM address. Then the write, as the
| original's 066360-066374 and 066386-06639C, so there's no jump back.

	.text
write_1:
	move.w	#(COPY_1 & 0xffff),-(sp)
	move.b	d0,1(sp)
	movea.w	(sp)+,a0
	move.b	d1,(a0)
	lea	(YM).l,a0
1:	btst	#7,(a0)			| wait while the chip is busy
	bne.s	1b
	move.b	d0,(a0)
	nop
2:	btst	#7,(a0)
	bne.s	2b
	move.b	d1,1(a0)
	rts

write_2:
	move.w	#(COPY_2 & 0xffff),-(sp)
	move.b	d0,1(sp)
	movea.w	(sp)+,a0
	move.b	d1,(a0)
	lea	(YM).l,a0
1:	btst	#7,(a0)
	bne.s	1b
	move.b	d0,2(a0)
	nop
2:	btst	#7,(a0)
	bne.s	2b
	move.b	d1,3(a0)
	rts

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
	bne.w	v_part
	.irp	register, 0x30,0x38,0x34,0x3c, 0x50,0x58,0x54,0x5c, 0x60,0x68,0x64,0x6c, 0x70,0x78,0x74,0x7c, 0x80,0x88,0x84,0x8c
	move.b	(a1)+,d1
	cmp.b	\register(a0),d1
	bne.w	v_part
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
	bne.w	v_part
	.endr
	move.b	0x27(a5),d1
	cmp.b	0xb4(a0),d1
	bne.w	v_part
| The channel holds this instrument already. Do what the load does apart from writing,
| and leave the registers and flags as it would.
v_same:	movea.l	(sp)+,a2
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
	movea.l	(sp)+,a1
	jsr	(TAKE_BUS).l
	move.b	(a1)+,d1
	jmp	(0x687c8).l		| the load, from its second instruction

| Something differs. Go through the instrument again from its start, writing the values
| that differ, with the driver's own routine. a0 is this channel's copies.
v_part:	movea.l	(sp),a1
	move.l	a3,-(sp)
	movea.l	a0,a3
	jsr	(TAKE_BUS).l
	move.b	(a1)+,d1
	cmp.b	0xb0(a3),d1
	beq.s	1f
	move.b	#0xb0,d0
	jsr	(WRITE).l
1:
	.irp	register, 0x30,0x38,0x34,0x3c, 0x50,0x58,0x54,0x5c, 0x60,0x68,0x64,0x6c, 0x70,0x78,0x74,0x7c, 0x80,0x88,0x84,0x8c
	move.b	(a1)+,d1
	cmp.b	\register(a3),d1
	beq.s	1f
	move.b	#\register,d0
	jsr	(WRITE).l
1:
	.endr
	movea.l	4(sp),a2
	clr.w	d4
	move.b	(a2),d4
	andi.w	#7,d4
	lea	(0x6881e).l,a2
	move.b	(a2,d4.w),d4
	move.b	9(a5),d3
	.irp	register, 0x40,0x48,0x44,0x4c
	move.b	(a1)+,d1
	lsr.b	#1,d4
	bcc.s	2f
	add.b	d3,d1
2:	cmp.b	\register(a3),d1
	beq.s	3f
	move.b	#\register,d0
	jsr	(WRITE).l
3:
	.endr
	move.b	0x27(a5),d1
	cmp.b	0xb4(a3),d1
	beq.s	4f
	move.b	#0xb4,d0
	jsr	(WRITE).l
4:	move.w	#0,(Z80_BUS).l
	movea.l	(sp)+,a3
	bra.w	v_same

| ---- a track's stereo setting, as it moves from side to side ----
| d1 is the value for register B4. 066324 writes nothing for a track that a sound effect
| has taken the channel from (bit 2 of its first byte).

	replace 065aa6, 8		| move.b #$b4,d0 and the call to 066324
	jmp	pan

	.text
pan:	btst	#2,(a5)
	bne.s	3f
	move.l	d3,-(sp)
	moveq	#0,d3
	move.b	1(a5),d3
	lea	(VOICE_KNOWN).w,a0
	tst.b	(a0,d3.w)
	beq.s	2f
	lea	(COPY_1+0xb4).w,a0
	bclr	#2,d3
	beq.s	1f
	lea	(COPY_2+0xb4).w,a0
1:	cmp.b	(a0,d3.w),d1
	bne.s	2f
| The chip has this value. Leave the registers as the write would.
	move.l	(sp)+,d3
	move.b	#0xb4,d0
	btst	#2,1(a5)
	bne.s	4f
	add.b	1(a5),d0
	bra.s	5f
4:	move.b	1(a5),d2
	bclr	#2,d2
	add.b	d2,d0
5:	lea	(YM).l,a0
	jmp	(0x65aae).l
2:	move.l	(sp)+,d3
3:	move.b	#0xb4,d0
	jsr	(0x66324).l
	jmp	(0x65aae).l

| ---- the update, and its walk over the tracks ----
| The update (065608) steps the 24 tracks in four loops of adda, tst and dbra. Here the
| loops are written out one track after another. The eight tracks of the third group are
| left out: none of them can ever be started (docs/notes/sound.md, section 7), so the
| original only ever tests them and finds them stopped. Effects do set bit 2 of FB40 and
| FB70, but never bit 7. The rest is as the original, with the driver's variables reached
| by short addresses. Each track routine is called with d7 holding what the original's
| loop count would be, though none of them reads it, and the update ends with a5, d7 and
| FFF80E as the original leaves them.

	replace 065608, 6
	jmp	update

.macro	track	count, routine
	lea	0x30(a5),a5
	moveq	#\count,d7
	tst.b	(a5)
	bpl.s	1f
	jsr	(\routine).l
1:
.endm

	.text
update:	clr.b	(0xf80e).w
	tst.b	(0xf807).w
	beq.s	1f
	jmp	(0x65aca).l		| paused
1:	jsr	(0x663d0).l
	jsr	(0x66174).l
	jsr	(0x660fa).l
	tst.l	(0xf80a).w
	beq.s	2f
	jsr	(0x65b86).l
2:	jsr	(0x65bc8).l		| a song starting ends the update in here
	lea	(0xfff840).l,a5
	tst.b	(a5)
	bpl.s	3f
	jsr	(0x656c0).l		| the drums
3:	clr.b	(0xf808).w
	.irp	count, 5,4,3,2,1,0	| the music's FM tracks
	track	\count, fm_track
	.endr
	.irp	count, 2,1,0		| its PSG tracks
	track	\count, psg_track
	.endr
	move.b	#0x80,(0xf80e).w
	.irp	count, 2,1,0		| the sound effects' FM tracks
	track	\count, fm_track
	.endr
	.irp	count, 2,1,0		| and their PSG tracks
	track	\count, psg_track
	.endr
	move.b	#0x40,(0xf80e).w
	lea	(0xfffc90).l,a5		| where the walk of the third group ends
	move.w	#-1,d7			| and its count (the word above is already 0)
	rts

| ---- a track's tick, written straight through ----
| On a tick with no new note, an FM track (06575E) calls the note timeout (065858), the
| automatic panning (065A36) and the vibrato (065880), then works out its frequency
| (0658DC, which calls 06592E) and writes it if it has changed. A PSG track (066480) does
| the same with its volume envelope (066556) in place of the panning. Most of those calls
| come straight back: the timeout and the volume envelope when their byte is 0, the
| panning in modes 0 and 1, and the vibrato while it waits. Here each is tested before it
| is called, the vibrato is written in, and the frequency is worked out in place when the
| track has vibrato and no pitch envelope (byte 0A is $80), which is nearly always.
| Anything else goes to the game's own code, with the registers as the original would
| have them there. A new note goes to the original too.
|
| The vibrato, as 065880-0658CE, going on to \on where the original returns, or to \off
| when the track has no vibrato.
.macro	vibrato	off, on
	btst	#7,0xa(a5)
	beq.s	\off
	tst.b	0x18(a5)		| still waiting to start
	beq.s	1f
	subq.b	#1,0x18(a5)
	bra.s	\on
1:	subq.b	#1,0x19(a5)		| ticks to the next step
	bne.s	\on
	movea.l	0x14(a5),a0
	move.b	1(a0),0x19(a5)
	tst.b	0x1b(a5)
	bne.s	2f
	move.b	3(a0),0x1b(a5)		| turn round
	neg.b	0x1a(a5)
	bra.s	\on
2:	subq.b	#1,0x1b(a5)		| a step
	move.b	0x1a(a5),d6
	ext.w	d6
	add.w	0x1c(a5),d6
	move.w	d6,0x1c(a5)
	add.w	0x10(a5),d6
.endm

| The frequency as 06592E works it out when byte 0A is $80: base, detune and vibrato.
.macro	vibrato_frequency
	moveq	#0,d6
	move.b	0x1e(a5),d0
	ext.w	d0
	add.w	d0,d6
	add.w	0x10(a5),d6
	add.w	0x1c(a5),d6
.endm

	.text
fm_track:
	subq.b	#1,0xe(a5)
	bne.s	1f
	jmp	(0x65764).l		| a new note
1:	tst.b	0x12(a5)
	beq.s	2f
	jsr	(0x65858).l		| the timeout; when it runs out, it returns to the update
2:	btst	#1,(a5)
	bne.w	fm_resting
	moveq	#0,d0			| the panning's mode, as 065A36 leaves it
	move.b	0x1f(a5),d0
	cmpi.b	#2,d0
	bcs.s	3f
	cmpi.b	#4,d0
	bcc.s	7f
	lsl.w	#1,d0			| modes 2 and 3 go to 065A5A, as pan_step
	bsr.w	pan_step
	bra.s	fm_vibrato
7:	lsl.w	#1,d0
	jsr	(0x65a44).l		| the original's jump by mode, with d0 as it has it
	bra.s	fm_vibrato
fm_still:				| no vibrato: the original's 0658DC from its second test
	tst.b	0xa(a5)
	beq.s	fm_return
	jmp	(0x658e4).l
fm_return:
	rts
3:	lsl.w	#1,d0
fm_vibrato:
	vibrato	fm_still, fm_frequency
| 0658DC, knowing the track isn't resting and its byte 0A has bit 7 set.
fm_frequency:
	btst	#2,(a5)
	beq.s	4f
	rts				| a sound effect has the channel
4:	cmpi.b	#0x80,0xa(a5)
	beq.s	5f
	jmp	(0x658f4).l		| a pitch envelope: the original works it out
5:	vibrato_frequency
	tst.b	(0xf80f).w
	beq.s	6f
	jmp	(0x65900).l		| channel 3 might be in its four-frequency mode
| The frequency is in d6. Write it, or if the chip has it already, leave the registers as
| the write would (as "frequency" above does).
6:	clr.w	d1
	move.b	1(a5),d1
	lea	(FREQUENCY_KNOWN).w,a0
	tst.b	(a0,d1.w)
	beq.w	f_new
	btst	#2,d1
	bne.s	3f
	lea	(COPY_1+0xa0).w,a0
	cmp.b	(a0,d1.w),d6
	bne.w	f_write
	move.w	d6,-(sp)		| the high byte
	move.b	(sp)+,d0
	cmp.b	4(a0,d1.w),d0
	bne.w	f_write
	move.b	#0xa0,d0
	add.b	d1,d0
	clr.w	d1
	move.b	d6,d1
	lea	(YM).l,a0
	rts
3:	lea	(COPY_2+0xa0-4).w,a0
	cmp.b	(a0,d1.w),d6
	bne.w	f_write
	move.w	d6,-(sp)
	move.b	(sp)+,d0
	cmp.b	4(a0,d1.w),d0
	bne.w	f_write
	move.b	d1,d2
	bclr	#2,d2
	move.b	#0xa0,d0
	add.b	d2,d0
	clr.w	d1
	move.b	d6,d1
	lea	(YM).l,a0
fm_done:
	rts
fm_resting:				| the panning and 0658DC do nothing
	vibrato	fm_done, fm_done
	rts

psg_track:
	subq.b	#1,0xe(a5)
	bne.s	1f
	jmp	(0x66486).l		| a new note
1:	tst.b	0x12(a5)
	beq.s	2f
	jsr	(0x65858).l
2:	tst.b	0xb(a5)			| the volume envelope
	beq.s	3f
	jsr	(0x6655e).l
3:	vibrato	psg_tone, psg_tone
| 066516.
psg_tone:
	tst.b	0xa(a5)
	beq.s	4f
	btst	#1,(a5)
	bne.s	4f
	btst	#2,(a5)
	bne.s	4f
	cmpi.b	#0x80,0xa(a5)
	bne.s	5f
	vibrato_frequency
	jmp	(0x6652c).l		| write the tone
4:	rts
5:	jmp	(0x66528).l		| a pitch envelope: the original works it out

| ---- a step of the automatic panning ----
| 065A5A-065AB2, which the tick above calls in modes 2 and 3, with the write of the
| stereo register (B4) done as "pan" above does it: skipped when the chip has the value,
| and the registers then left as the write would leave them. Written out here it needs no
| jumps out and back, and no register saved, since d0 can index the copy.

pan_step:
	move.b	0x24(a5),d0		| ticks at this position
	cmp.b	0x23(a5),d0
	bne.s	1f
	move.b	0x22(a5),d3		| on to the next position
	cmp.b	0x21(a5),d3
	bpl.s	2f
	cmpi.b	#2,0x1f(a5)
	bne.s	8f
	rts				| mode 2 stops at the end
8:	clr.b	0x21(a5)
2:	clr.b	0x24(a5)
	addq.b	#1,0x21(a5)
1:	moveq	#0,d0			| the value, from the table at 065AB4
	move.b	0x20(a5),d0
	subq.w	#1,d0
	lsl.w	#2,d0
	lea	(0x65ab4).l,a0
	movea.l	(a0,d0.w),a0
	moveq	#0,d0
	move.b	0x21(a5),d0
	subq.w	#1,d0
	move.b	(a0,d0.w),d1
	move.b	0x27(a5),d0
	andi.b	#0x37,d0
	or.b	d0,d1
| d1 is the value for B4, and d0 holds no more than a byte.
	btst	#2,(a5)
	bne.s	5f			| a sound effect has the channel: 066324 writes nothing
	move.b	1(a5),d0
	lea	(VOICE_KNOWN).w,a0
	tst.b	(a0,d0.w)
	beq.s	4f
	lea	(COPY_1+0xb4).w,a0
	bclr	#2,d0
	beq.s	3f
	lea	(COPY_2+0xb4).w,a0
	move.b	d0,d2			| as 066376 leaves it
3:	cmp.b	(a0,d0.w),d1
	bne.s	4f
	addi.b	#0xb4,d0		| the chip has it
	lea	(YM).l,a0
	bra.s	6f
4:	move.b	#0xb4,d0
	jsr	(0x66324).l		| take the bus and write
	bra.s	6f
5:	move.b	#0xb4,d0
6:	addq.b	#1,0x24(a5)
	rts
