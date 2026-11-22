# The sound driver

Read from `disasm/gunstar.dis` and the ROM with the profiles in `scratch/prof/` beside it, and
checked with logs of every sound-chip write made while playing (how those were made is under
"Tools" at the end). Addresses are 68000 addresses in hex; RAM is written without the leading
`FF`. Anything not checked against the code or a run says "probably".

## 1. Summary

The game's music and sound effects are played by a driver on the 68000 at `065600`-`068BB3`,
called once every vertical blank from `000C88`, on late frames as well as on time ones. It is a
member of Sega's SMPS family, 68000 version, and is closely related to the driver in Sonic the
Hedgehog (1991): the RAM layout, the song and effect header formats, the sound queue and
priorities, the tempo method, most of the command numbers and the Z80 sample player all match
it. It keeps 24 tracks of `$30` bytes from `F840`: ten for music (one drum track, six FM, three
PSG), six for sound effects (three FM, three PSG) and eight more that can never be started. Each
call it steps every playing track by one tick, reads new notes and commands from the track's
byte stream when a note ends, and writes the YM2612 and PSG. Drum samples are played by a small
Z80 program that the driver loads at power-on and talks to through bytes at the top of the Z80's
RAM. A call costs 12,500 to 18,800 cycles in the profiles (10% to 15% of a frame). About a third
of that is writing the YM2612, where each write costs about 250 cycles because the chip is busy
for 192 cycles after every data write, and most of those writes put back a value the register
already holds: two thirds of the frequency writes, and nine in ten of the instrument loads that
the weapons' sound effects make over and over.

## 2. Routines

Cycles are per driver call, from `ship_2p_flame` (960 calls) unless another profile is named.

| Address | What it does | How often | Cost |
|---|---|---|---|
| `065600` | Entry: jumps to `065608`, the update. | once a vblank | 12,493 in all; 1,390 of its own (the loop over 24 tracks) |
| `065604` | Init entry: jumps to `06627C`, which loads the Z80 program and stops everything. | once, at power-on from `000418` | |
| `065608` | The update. Clears `F80E`; if `F807` is set, does pause or unpause instead (`065ACA`). Otherwise runs `0663D0`, `066174`, `0660FA`, the queue (`065B86`) if anything is in it, `065BC8`, then the tracks. | | |
| `0656C0` | Drum (DAC) track: on a new note, sends a sample number to the Z80. | 1 | 87 |
| `06575E` | One FM track's tick (music and effects). | 6.0 | 8,441 with everything it calls |
| `065788` | Reads the next note: commands, then the note (`0657BE` turns it into a frequency with a divide by 12), then its duration (`0657F0` multiplies it by the track's tempo divider by repeated adding), then `065810` sets up the note. | 0.55 | 2,427 with commands |
| `065858` | Note timeout (command E8): counts down `12`, keys off when it runs out. | 8.3 (FM and PSG) | 314 |
| `065880` | Vibrato ("modulation", command F0). | 8.3 | 989 |
| `0658D0` / `0658DC` | Writes the FM frequency (registers A4 then A0) when a note starts, and every tick after that while byte `0A` of the track is not zero. | 4.55 writes a call | 1,217 of its own |
| `06592E` | Works out the frequency to write: base + detune + vibrato + pitch envelope (`0A` low bits, table `068BD4`). Also used for PSG. | 6.7 | 762 |
| `0659D0` | The same for channel 3 in its four-frequency mode (command FE). | never in the profiles | |
| `065A1C`, `065A36` | Automatic panning (command E4), on a new note and every tick. Almost always off. | 5.5 | 432 |
| `065ACA` | Pause: every vblank while paused, sets all six pans to 0, keys off all six channels and silences the PSG. `065B06` is unpause: puts the pans back. | while paused | |
| `065B86` | Takes the queue `F80A`-`F80D`, keeps the request with the highest priority (table `068FAE`) and puts it in `F809`. | 0.25 | 87 |
| `065BC8` | Starts the sound in `F809`: song (`065C56`), effect (`065DE6`), drum sample (`065C36`) or command (fade, stop). | 1 | 289 with what it calls |
| `065FB8`, `06606A`, `06624E` | Stop the sound effects; stop the "special" effects; clear the music's RAM. Used when a song starts. | | |
| `0660DE` / `0660FA` | Fade out (request F6): every third vblank turns the music down a step; after 40 steps, stops everything. | 1 | 46 when not fading |
| `066174` | Tempo (below). | 1 | 115 |
| `0661DC`, `06621C` | Silence the FM chip; stop everything and clear the driver's RAM. | | |
| `06627C` | Loads the Z80 program (below). | power-on | |
| `0662F0`, `06630C`, `066318` | Key on, key off. | | 71 |
| `066324`, `06633C` | Write one YM register with the bus request and release around it (track's channel, or port 0 absolute). | | |
| `06634E` | Write one YM register of the track's channel: adds the channel number, and goes to port 1 for channels 4 to 6. | 15.7 | |
| `06635A`, `066380` | Write a register to port 0 / port 1: wait while the chip is busy, write the address, wait again, write the data. | 6.0 / 10.4 writes | 3,101 for all YM writing (`06634E`-`06639D`) |
| `06639E` | Ask for the Z80's bus and wait for it; if the Z80 says it is in the middle of a write (`A01FFD` bit 7), give the bus back, wait, and ask again. The caller releases the bus with a write of 0 to `A11100`. | 8.2, of which 2.5 retries | 860, plus 164 in the releases |
| `0663D0` | One-time music volume shift (commands FF 03 / FF 04). | 1 | 42 when off |
| `066480` | One PSG track's tick. `0664A6` reads notes, `0664DA` looks up tone values (table `066628`), `06650A` writes the tone, `066556` steps the volume envelope (table `068C98`), `0665A8` writes the volume, `0665FA` silences. | 3.0 | 1,981 with what it calls |
| `0685DC` | Command dispatcher for bytes E0-FF: a table of 32 branches at `0685E6`. | 0.6 | 1,852 with what it calls (most of it instrument loads) |
| `06878A` / `0687B4` | Command EF, load an instrument ("voice"): 25 YM writes. | 0.24 | about 7,100 each |
| `068826` | Rewrite an FM channel's output levels after a volume change. | small | |

Not routines of the driver, but part of it:

- `000C88`, called at step 6 of every finished frame and from the late-frame path of the
  vertical blank interrupt. If the word `F762` isn't 0 it counts it down. Otherwise, if `F764`
  holds a sound, it hands it to `003196` and clears `F764` if that took it. Then, unless the
  byte `F745` says the driver is already running, it sets `F745`, calls `065600` and clears
  `F745`. So `F764`/`F762` is a second queue for a sound to be played after a delay counted in
  vblanks (most uses set a delay of 18).
- `003196`, the game's "play a sound" routine (170 callers). It puts the sound number from `d0`
  into the first of `F80A`-`F80D` that is free (bit 7 clear) or already holds the same number,
  and returns with the zero flag set if all four were full.
- Power-on (`000418`-`00042A`): calls `065604`, puts F9 (stop everything) in the queue, and calls
  the driver once with interrupts still off.

## 3. Data

### Driver variables, `F800`-`F83F`

| Address | Meaning |
|---|---|
| `F800` | Priority of the sound effect playing. Cleared when any effect track ends. |
| `F801`, `F802` | Tempo counter and tempo. |
| `F803` | "Communication" byte, set by command E2 (never seen to run). |
| `F804`, `F806` | Fade-out steps left, and the delay between steps. |
| `F807` | Pause request: 1 pause, `$80` unpause, set by the game at `000C5C`. |
| `F808` | `$80` while the drum track is being processed. |
| `F809` | The sound to start this call; `$80` for none. 0 would run the init again. |
| `F80A`-`F80D` | The sound queue. |
| `F80E` | Which group of tracks is being processed: 0 music, `$80` effects, `$40` the third group. |
| `F80F` | Channel 3's four-frequency mode is on. |
| `F810`, `F818` | Its four operator frequency offsets, for music and for effects. |
| `F820`, `F824` | The music's instrument table, and the "special" effects' instrument table. |
| `F828`-`F82A` | The one-time volume shift: state, FM amount, PSG amount. |

### Tracks, `F840`-`FCBF`

| Track | Addresses | Kind |
|---|---|---|
| 0 | `F840` | Music drums (also uses FM channel 6's pan) |
| 1-6 | `F870`-`F960` | Music FM 1-6 |
| 7-9 | `F990`-`F9F0` | Music PSG 1-3 |
| 10-12 | `FA20`-`FA80` | Effect FM 3, 4, 5 |
| 13-15 | `FAB0`-`FB10` | Effect PSG 1-3 |
| 16-23 | `FB40`-`FC90` | The third group: FM at `FB40`, PSG at `FB70`, six more never used. None of these can be started (section 7). |

Each track is `$30` bytes:

| Offset | Meaning |
|---|---|
| `00` | Flags. Bit 7 playing; bit 4 hold (command E7: no key off before the next note); bit 2 the channel is taken by a sound effect, so write nothing; bit 1 resting; bit 0 held by command FF 01. |
| `01` | Channel: 0-2 and 4-6 are FM channels 1-6 (bit 2 means the chip's second port); `$80`, `$A0`, `$C0` are PSG 1-3; `$E0` is PSG 3 driving the noise channel. |
| `02` | Tempo divider: durations are multiplied by it. |
| `04` (long) | Where the track is reading. |
| `08` | Transpose, in semitones. |
| `09` | Volume, as attenuation (FM adds it to the carriers' output levels; PSG adds it to the 4-bit attenuation). |
| `0A` | Bit 7 vibrato on; bits 0-6 a pitch envelope number (table `068BD4`, 8 envelopes). While this byte isn't 0 the frequency is written every tick. |
| `0B` | FM: the instrument number. PSG: the volume envelope number (table `068C98`). |
| `0C` | PSG volume envelope position. |
| `0D` | Subroutine stack pointer: starts at `$30` and goes down by 4 for each call (command F8). |
| `0E`, `0F` | Duration counter, and the duration it was loaded with. |
| `10` (word) | FM: frequency as the chip wants it (block in bits 11-13, F-number below). PSG: tone value. Drums: the last note. |
| `12`, `13` | Note timeout counter and its reload (command E8). |
| `14` (long) | Where the vibrato settings are (in the track data, after command F0). |
| `18`-`1B` | Vibrato: wait before starting, ticks between steps, step size, steps before turning round (halved). |
| `1C` (word) | Vibrato's current offset. |
| `1E` | Detune. |
| `1F`-`24` | Automatic panning: mode, table (`065AB4`), position, end, speed and its counter. |
| `20` (long) | Effect tracks: their instrument table. This overlaps the automatic panning bytes (section 7). |
| `25` | FM: the instrument's algorithm and feedback byte, kept for volume changes. PSG: the noise setting. |
| `26` | Pitch envelope position. |
| `27` | The pan, AM and FM sensitivity byte for register B4. |
| `28`-`2F` | Loop counters (command F7 picks one by number). The subroutine stack grows down into the same bytes, as in Sonic 1. |

### ROM data

- `068BB4`: eight pointers, in the same order and with the same meaning as the block Sonic 1's
  driver starts with: priorities (`068FAE`), "special" effects (`069128`), songs (`068F42`),
  effects (`069028`), pitch envelopes (`068BD4`, where Sonic 1 has its speed-up songs), PSG
  volume envelopes (`068C98`), the first effect number (`$A0`), and the update's address
  (`065608`).
- Songs (numbers 81-9B): a header of a relative pointer to the instrument table, the number of
  drum and FM tracks, the number of PSG tracks, the tempo divider and the tempo, then per track a
  relative pointer, transpose and volume (PSG tracks add their `0A` and `0B` bytes). This is
  Sonic 1's format. With 7 drum and FM tracks the driver turns the DAC off so that FM channel 6
  can play music (`065CE2`).
- Effects (numbers A0-DF): a header of instrument table, tempo divider and track count, then per
  track flags, channel, pointer, transpose and volume. Sonic 1's format again.
- Instruments are 25 bytes: the algorithm/feedback byte, then 20 operator registers in the order
  of the table at `06889E`, then the four output levels.
- Frequencies: the FM note table is 12 words at `066468`; PSG tones are a table at `066628`.

### The sound numbers (`065BC8`)

| Number | What it does |
|---|---|
| 81-9B | A song. |
| 9C-9F | Nothing. |
| A0-DF | A sound effect. |
| E0-F5 | A drum sample played straight away: sample number plus `$A8`, so `$88`-`$9D`. |
| F6 | Fade out the music. |
| F7 | Stop the sound effects. |
| F8 | Stop the "special" effects. |
| F9 | Stop everything. |
| FA-FF | Nothing. |

### The commands (`0685E6`)

The numbers E0-E2, E6-E8, EC, EF, F0, F2, F3 and F5-F8 do the same as in Sonic 1's driver; the
others have been moved or are new.

| Byte | Handler | What it does | Seen to run |
|---|---|---|---|
| E0 | `068680` | Pan, AM and FM sensitivity | yes |
| E1 | `0686A0` | Detune | |
| E2 | `0686A6` | Set `F803` | no |
| E3 | `0686AE` | Silence this channel's operators, then stop the track | no |
| E4 | `0686B6` | Automatic panning | rarely |
| E5 | `0686DE` | Volume change, one amount for PSG and another for FM | |
| E6 | `0686EE` | FM volume change | yes |
| E7 | `0686F8` | Hold the next note | yes |
| E8 | `0686FE` | Note timeout | |
| E9 | `068708` | LFO and AM settings (section 7: looks broken) | no |
| EA | `06875C` | Set the tempo | |
| EB | `06876A` | Put a sound in the queue | |
| EC | `068772` | PSG volume change | |
| ED, EE | `06877A`, `068782` | Write any YM register (this channel's, or absolute on port 0) | |
| EF | `06878A` | Load an instrument | yes, often |
| F0 | `0688B6` | Vibrato settings, and turn it on | yes |
| F1 | `0688DA` | Set byte `0A`, one value for PSG and another for FM | |
| F2 | `0688EC` | Stop the track; when an effect ends, give the channel back to the music and reload its instrument | yes |
| F3 | `0689C2` | PSG noise | |
| F4 | `0689DC` | Set byte `0A` | |
| F5 | `0689E2` | PSG volume envelope | |
| F6 | `0689E8` | Jump | yes |
| F7 | `0689F4` | Loop | yes |
| F8, F9 | `068A0E`, `068A20` | Call, return | yes |
| FA | `068A34` | This track's tempo divider | |
| FB | `068A3A` | Transpose | yes |
| FC, FD | `068A42`, `068A4A` | Vibrato on, off | |
| FE | `068A52` | Channel 3's four-frequency mode | no |
| FF | `068662` | Five more, by the next byte: 00 SSG-EG on all operators, 01 hold or release all music tracks, 02 tempo divider of all music tracks, 03 turn the music down once, 04 turn it back up | no |

"Seen to run" means some profile executed the handler; blank means not checked or not reached.

### The Z80 program

`06627C` stops the Z80, copies `$1F28` bytes from ROM `0666B4` (up to `0685DB`, where the
command dispatcher starts) to the Z80's RAM, writes `$14 $89 $07 $80` to `1FF8`-`1FFB`, pulses
the Z80's reset, gives the bus back, and stops everything. The program, decoded by hand:

- It sets the bank window to ROM `078000` from `1FFA`/`1FFB`, then waits for `1FFF` to have bit 7
  set: that is a request for sample number `$81` and up.
- It plays 4-bit delta-coded samples (the same 16-entry delta table as Sonic 1's sample player)
  by writing YM register 2A, with a delay loop between samples whose length is the sample's
  pitch byte. It turns the DAC on (2B = `$80`) when a sample starts and off when it ends.
- Samples `$81`-`$88` are in the Z80's own RAM (12-byte entries at Z80 `016B`, which is ROM
  `06681F`). Later ones are read from ROM through the bank window (entries at ROM `078914`).
- Around each YM write it sets `1FFD` to `$80` and clears it afterwards. This is what the 68000
  checks in `06639E`: if it stopped the Z80 between those two points, the Z80 would go on to
  write sample data to whatever register the 68000 selected last, so it backs off and tries again.
- A new request interrupts the sample playing, unless bit 7 of the sample's sixth byte says it
  can't be interrupted.
- `1FF6`: the 68000 sets it to `$80` when it requests a sample as a sound effect, and the music's
  drum track sends nothing while it is set. The Z80 clears it as the sample starts and sets it
  again for the length of a sample read from ROM (probably; read by hand, not traced).
- The music's drum notes `$81`-`$88` request those samples; `$89`-`$8B` all play sample `$85` with
  three pitches from the table at `06575A`, which the 68000 writes into that sample's pitch byte
  (Z80 `01A6`) first. Sonic 1 plays its timpani the same way.

## 4. A frame, step by step

1. `000C88` handles the delayed request and calls `065600`.
2. If paused, the pause path runs and the call ends: nothing advances while paused.
3. `0663D0`, `066174` (tempo), `0660FA` (fade out).
4. If the queue has anything, `065B86` picks one request, by priority, and clears all four
   slots. Only one new sound can start in a call; the others are dropped, as in Sonic 1.
5. `065BC8` starts it. A song start ends the call there: no track is stepped that vblank.
6. The drum track, then six music FM tracks, three music PSG, three effect FM, three effect PSG,
   and the eight tracks of the third group. A track whose bit 7 is clear costs about 30 cycles.
7. For each playing track, the duration counter goes down by one. If it reaches 0, the track
   reads commands until it finds a note, keys the old note off (unless held), works out the
   frequency, writes it and keys on. Otherwise the tick runs the note timeout, the automatic
   panning, the vibrato and, if `0A` is not zero, writes the frequency again.

An effect on an FM or PSG channel sets bit 2 of the music track for that channel. The music
track goes on being stepped so it keeps time, but writes nothing until the effect ends. Then
command F2 reloads the music's instrument on the channel and marks it resting until its next note.

**Tempo.** Every `F802` vblanks, `066174` adds one to the duration counter of every playing music
track, which holds the music back by one tick. A tempo of `$17` means 22 ticks in every 23
vblanks. Sound effects aren't affected.

**Reaching the Z80 and the YM2612.** Every group of YM writes asks for the Z80's bus first
(`06639E`) and gives it back after. Then each write (`06635A`, `066380`) waits while bit 7 of the
YM status is set, writes the address, waits again, and writes the data. The PSG is written
directly at `C00011` and needs neither. In `ship_2p_flame` a call asks for the bus 8.2 times and
makes 16.4 YM writes.

## 5. Where the time goes

### By part, cycles per call

| Part | `jungle_1p_force` | `ship_2p_flame` | `ship_2p_lightning` |
|---|---|---|---|
| Whole call | 13,371 | 12,493 | 18,847 |
| Loop over the 24 tracks (`065600`) | 1,399 | 1,390 | 1,400 |
| FM tracks' bookkeeping (stepping, notes, timeout, vibrato, frequency, panning) | 4,961 | 4,766 | 5,265 |
| PSG tracks | 1,083 | 1,131 | 1,131 |
| Commands, apart from the YM writes they make | 594 | 451 | 1,505 |
| Starting sounds, queue, tempo, fades, drums | 777 | 666 | 1,431 |
| YM writes (`06634E`-`06639D`, key on/off, wrappers) | 3,713 | 3,229 | 6,899 |
| Asking for the Z80's bus (`06639E`) | 844 | 860 | 1,217 |

The other profiles fall in between: `mine_2p_flame` 13,930, `mine_2p_chaser` 14,168,
`dice_2p_chaser` 16,243, `jungle_2p_flame` 17,129. `scratch/sound/buckets.py` and
`scratch/sound/account.py` print these from any profile.

### The YM2612 and the bus

Writing the chip, and the bus requests and releases around it, come to 34% to 44% of a call:
4,250 cycles in `ship_2p_flame` and 8,350 in `ship_2p_lightning`. Of that:

- Waiting for the YM's busy flag: 1,422 cycles a call in `ship_2p_flame`, 3,029 in
  `ship_2p_lightning`. Both emulators the project uses (PicoDrive and BlastEm) hold the flag for
  192 68000 cycles after each data write. That is probably close to the real chip, but it hasn't
  been checked on hardware. The flag is never set after an address write, so the second wait in
  each write never loops in the profiles.
- So a write costs about 190 cycles inside the write routines, and about 250 with the caller's
  loop and the call. When writes come back to back, the 192-cycle busy time is the floor. The
  code between writes takes about 130 cycles, and the wait loop runs off the remaining 60.
  Making that code faster would only make the wait longer, so the only way to make writing the
  chip cheaper is to make fewer writes.
- Asking for the bus: about 105 cycles each, plus 20 to give it back. In 25% to 34% of requests
  the Z80 was in the middle of its own write and the request had to be made again (2.1 to 3.9
  retries a call, 100 to 200 cycles). The grant itself never had to be waited for in PicoDrive.
  On real hardware it can take a few cycles more.

### Writes that change nothing

From the write logs, counting a write as "unchanged" if the register already held the value
(frequency writes are counted in pairs, since the high byte is only a latch). Figures are per
video frame of play.

| | `jungle_1p_force` | `ship_2p_flame` | `ship_2p_lightning` |
|---|---|---|---|
| Frequency pairs | 4.15, 63% unchanged | 4.32, 76% | 4.27, 72% |
| Instrument loads | 0.32, 81% unchanged | 0.37, 90% | 0.67, 93% |
| Output levels, counting those in instrument loads | 82% unchanged | 89% | 92% |
| Key on/off | 5% | 9% | 6% |
| PSG tone | 50% | 53% | 53% |

- **Frequencies.** Byte `0A` is `$80` (vibrato on) for music FM 1-4 and for the weapons' effects
  nearly all the time (a run of 1,800 frames on the airship, recorded from RAM). So their
  frequency is worked out and written every tick, even while the vibrato is still in its wait or
  doesn't move that tick. Across all 27 songs in the sound test below, 68% of frequency pairs
  change nothing (184,418 pairs in 49,797 frames, 126,056 unchanged).
- **Instrument loads.** Nearly all of them come from one track, the effect track on FM 5 (`FA80`):
  1,257 of 1,326 loads in the flame run and 2,322 of 2,410 in the lightning run. It is the weapon
  sound, restarted every few frames, and each restart begins with command EF, which loads the
  same instrument into the same channel again: 25 writes and one bus request, about 7,100 cycles.
  In the songs, instrument loads are rare (723 in the whole sound test) and nearly all of them
  change something.
- **Tracks that do nothing.** The third group's eight tracks are never playing, and they can't be
  (section 7). Testing them costs about 330 cycles a call.

### The second call on late frames

In `ship_2p_flame` the driver came to 17,700 cycles for each finished frame, because it ran 960
times for 676 finished frames. But only the call at step 6 counts against a frame being on time.
The call from the late-frame path happens once the frame is already late, and the frame still
finishes long before the vblank after (the work is at most about 113% of a frame). So it only
uses time that would otherwise be idle. A cycle saved in the driver is worth one cycle to every
frame's budget, not 1.4.

## 6. What could be made faster

The savings are cycles per call, and so per frame of game. The figures for the redundant writes
come from the write logs, which come from runs played on PicoDrive like the profiles but are not
the same stretches. In the profiled stretch of `ship_2p_flame` there were 0.24 instrument loads a
call, against 0.37 a frame over the minute logged.

### A. Don't write a frequency that is already there

- **Where:** `0658F8`-`065924`, after `06592E` has worked out the value and before the bus request.
- **What:** keep the last value written to each FM channel's frequency (a word for each of the 6
  channels, indexed by byte `01`, shared by music and effect tracks), and skip the bus request
  and both writes when the new value is the same. Store the new value when writing. The
  four-frequency path at `0659D0` writes channel 3's ordinary frequency registers too, so it has
  to update or forget channel 3's entry. Start with every entry marked unknown.
- **Saving:** a skipped pair saves about 600 cycles: 146 for the bus request with its retries,
  2 × 182 for the writes, 54 for three calls, 20 for the release and a few moves. The test costs
  about 30 on every frequency write. `jungle_1p_force`: 2.62 × 600 − 4.15 × 30 ≈ 1,450 a call.
  `ship_2p_flame`: 3.29 × 600 − 4.32 × 30 ≈ 1,840. `ship_2p_lightning`: 3.08 × 600 − 4.27 × 30 ≈ 1,720.
- **What could go wrong:** the high byte (A4-A6) is a latch, shared between channels, which only
  takes effect when the low byte is written. A pair has to be skipped or written whole, never
  half. Any other writer of these registers that doesn't keep the copy up to date (the
  four-frequency path, a future change) would leave a wrong note playing. Needs 12 bytes of
  free RAM. `FB90`-`FCBF` is probably free: it stayed 0 through 1,800 frames on the airship, no
  instruction in the listing names it, and the stop routine's clear ends at `FB8F`. A watch on
  writes to it would make sure.
- **Proof:** the sound test and `regstate.py` (below) on the original and the changed ROM, with
  every song and effect. It allows writes that change nothing to disappear, and nothing else.

### B. Don't reload an instrument that is already loaded

- **Where:** `0687B4`, the instrument load (from command EF at `06878A`, and from `066020`,
  `06609E` and `068966`, where an effect gives a channel back).
- **What:** before asking for the bus, check whether the channel already holds exactly what the
  load would write, and if so, write nothing. Byte `25` of the track must still be set from the
  instrument, since volume changes use it later. There are two ways to know the channel's state:
  1. Keep a record for each channel of the last load: the instrument's address, the volume
     (byte `09`) and the B4 byte. Update the volume when `068826` rewrites the output levels.
     Forget the record when anything else writes that channel's operator registers or B4:
     `0661A8` (command E3), `0661DC` and `06621C` (silence and stop), the E9 handler, the pause and
     unpause paths, commands E0, E4, ED and EE, and FF 00.
  2. Keep a copy of every YM register (about 2 × `$B8` bytes) that all three low-level writers
     (`06634E`, `06635A`, `066380`) update. Then compare the 25 values with it before asking for
     the bus. This is more RAM and touches every write, but there is no list of other writers
     to get wrong, and it also covers A and the remaining output-level and pan writes.
- **Saving:** about 7,100 cycles for each load skipped, less the check: about 60 for the record,
  about 750 for comparing 25 values. With the record, `jungle_1p_force`: 0.26 × 7,100 ≈ 1,850 a
  call. `ship_2p_flame`: 0.33 × 7,100 ≈ 2,360 (about 1,500 in the profiled stretch).
  `ship_2p_lightning`: 0.62 × 7,100 ≈ 4,430. It depends on the weapons: it is the weapon sound
  that reloads.
- **What could go wrong:** with the record, any writer missing from the list leaves a wrong
  instrument on a channel. The load happens while the previous note may still be sounding, but
  skipping writes of the same values changes nothing in the chip. SSG-EG registers (90-9E) are
  among the 25; writing the same value back doesn't restart anything as far as is known, but
  that is probably and not checked.
- **Proof:** as A. Also play the airship with flame and lightning and compare the chip state
  frame by frame over stretches where neither ROM has a late frame (where the game's requests
  come at the same moments).

### C. Leave out the third group of tracks

- **Where:** `065698`-`0656BA`.
- **What:** none of the eight tracks can ever be started (section 7), so the loop that tests them
  every call could go, or test only `FB40` and `FB70` to stay closer to the original.
- **Saving:** 8 tracks × about 40 cycles plus the setup: about 330 a call (from the profile:
  96 + 64 + 80 + 84 for the loop's four instructions, and the two before it).
- **What could go wrong:** nothing if the reading in section 7 is right. If the bytes `FB40`-`FC90`
  were ever written by something else with bit 7 set, the original would play garbage there and
  the changed one wouldn't, which would show in the sound test.
- **Proof:** the sound test, plus a watch for writes to `FB40`-`FCBF` during play.

### D. Test before calling

- **Where:** the tick at `065778`-`065784`, and `066496`-`06649E` for PSG.
- **What:** test byte `1F` before calling the automatic panning (`065A36`) and byte `12` before
  calling the note timeout (`065858`), and skip the call when they are 0. Each routine's first
  action is that same test.
- **Saving:** panning: about 108 cycles a track now (call 18, routine 90) against 22 for a test
  and branch, × 5.5 FM tracks ≈ 470, so about 400 taking the profile's 432 + 98. Note timeout:
  463 now against 8.3 × 22 = 182, about 280. Together about 680 a call.
- **What could go wrong:** `065858` throws away its caller's return address when the timeout
  runs out, so it can't be moved inline carelessly. The test in front of the call doesn't change
  that.
- **Proof:** the sound test; the changes should leave the write logs identical write for write.

### Together

A to D come to about 4,300 cycles a call in `jungle_1p_force`, 5,200 in `ship_2p_flame` and
7,100 in `ship_2p_lightning`: 3.4% to 5.6% of a frame. In the heaviest stretch the frames are 5%
to 15% over, so this helps the frames that are only a little over.

### Things not to do, or not yet

- **Dropping the late-frame call.** The music's tempo is counted in vblanks, and the late-frame
  call is what keeps it going while the game is slow. Without it the music would lose a tick on
  every late frame: in the stretch profiled for `ship_2p_flame` it would play at 70% speed (676
  ticks in 960 vblanks), and the sound effects would stretch the same way. And as section 5 says,
  that call costs nothing that matters. Running it later, in the idle time after the frame
  finishes, would save nothing either, and would make the music jitter.
- **Holding the Z80's bus for the whole call,** as Sonic 1 does. It would save most of the 8 bus
  requests and releases, about 1,000 cycles. But the Z80 would be stopped for 12,000 cycles
  every vblank instead of a few hundred at a time, and the drum samples would pause for about a
  tenth of the time. That would be audible.
- **Leaving out the busy waits** or the wait after the address write. Writes can be lost on real
  hardware. The wait after the address write never loops in the emulators anyway, so leaving it
  out would save only about 20 cycles a write.
- **Making the write routines faster.** As section 5 says, the busy time sets the pace for writes
  in a row. It might help writes that come alone, but A and B take most of those away.
- **The divide at `0657CE`** (about 140 cycles on each new FM note, 70 a call). A table of 128
  entries would save most of that. Small.
- **Writing PSG values that changed.** PSG writes need no bus request and cost about 20 cycles.
  Not worth the risk.
- **Moving the driver to the Z80.** It would take the whole 12,500 off the 68000, but it means
  rewriting the driver. It doesn't belong with careful changes like these.

## 7. Possible bugs and oddities

- **The "special" sound effects can't be started.** In `065BC8`, numbers up to DF go to the effect
  loader. The test after that sends numbers below E0 to the special loader at `065EEC`, but none
  are left by then, so E0 plays drum sample `$88` instead. The special loader never runs, so the
  third group of tracks (`FB40`-`FC90`) can never play, yet `065600` tests all eight of them every
  call. Sonic 1's driver has a range of special effects at this point. Sure from the code, and
  `065EEC` ran 0 times in every profile. A test just before it (`065BFE`, numbers below DF) can't
  succeed either.
- **A pitch envelope ending writes a wrong frequency.** When an FM track's pitch envelope reaches
  its end marker (`$83`), `06592E` keys the note off and returns. But the caller writes the
  frequency anyway, and `d6` then holds `$0083`, so the released note's frequency becomes block 0,
  F-number `$83`: the end of the note would drop in pitch. Envelopes 1, 3, 7 and 8 end with `$83`.
  For PSG the tone is written to a channel just silenced, which is harmless. Read from the code;
  it doesn't happen in the three logged runs (searching the logs for a key off followed by A4 = 0,
  A0 = `$83` finds nothing). A song using one of those envelopes on an FM note longer than the
  envelope would show it.
- **Command E9 looks broken.** `068708` branches on flags that the move before it doesn't set (the
  flags come from the dispatcher's shift, so the branch is never taken). It then takes the
  instrument table from offset `20` even for music tracks. It moves `a0` where it reads through
  `a1`, so the four bytes it uses as the AM mask come from the start of the instrument table, not
  the instrument. Never run in any profile. Fairly sure from the code; whether any song uses E9
  hasn't been checked.
- **Effect tracks keep their instrument table where the automatic panning keeps its settings.**
  The effect loader stores a long at offset `20`, and command E4 writes bytes `20`-`24`. An effect
  that used automatic panning and then loaded an instrument would get it from a wrong address.
  Probably no effect does this; not checked.
- **Drum notes above `$8B`** read their pitch from past the three-entry table at `06575A`: `$8C`
  gets 0, and higher notes get bytes of code. Probably unused.
- **While paused**, the driver writes all six pans to 0, keys off all six channels and silences
  the PSG every vblank, about 12 YM writes a vblank. Harmless. Unpausing restores channel 6's pan
  from the drum track's byte as well as from FM 6's (it walks the tracks from `F840`). Also
  harmless.
- **Sounds asked for in the same frame compete,** and how many survive depends on slowdown. Only
  one new sound starts per call, and the others in the queue are dropped. On an on-time frame,
  everything the game asks for in that frame competes. On a late frame, the second call empties
  the queue partway through the frame, so more of the requests get played. So making the game
  faster changes which sound effects are heard, a little. This matters when comparing runs: a
  faster ROM won't match the original sound for sound during play.
- **The priority is cleared** (`068918`) when any effect track ends, even if a more important
  effect is still playing on another channel. Sonic 1 does the same.
- **Tempo divider 0** (only possible through command FF 02) makes `0657F0` count round 256 times:
  durations multiplied by 256.
- **The delayed request in `000C88`** counts down on late-frame calls too, so its delay is in
  vblanks, not game frames. This is probably what was intended.

## 8. Open questions

- Does the real YM2612 hold its busy flag for the same 192 cycles as the emulators? If it is
  longer, the writes cost more on hardware than in the profiles, and A and B save more.
- The Z80 reads samples above `$88` from ROM through the bank window, and each of those reads
  stops the 68000 for a few cycles. Neither the size of that on hardware nor whether PicoDrive
  counts it has been checked. Only the sound effects' samples (numbers E1-F5) do it; the music's
  drums are in the Z80's RAM. It is probably a few hundred cycles a frame while such a sample
  plays.
- Is `FB90`-`FCBF` really free? A write watch over long play would answer it.
- Which sound effect is the weapon sound on `FA80`, and does each weapon restart it every few
  frames? The logs show the reloads but not the request numbers.
- The handling of `1FF6` between the 68000 and the Z80 was read by hand from the Z80 program and
  not traced.
- The level 4 (horizontal) interrupt vector points into RAM at `FFEE00`. Whether that code ever
  touches the Z80's bus, which would clash with the driver's requests, hasn't been checked. The
  game's own uses of the bus during play (`009974`, `009B94`, `00A6DE`) turn interrupts off first,
  so the driver can't interrupt them.
- Sonic Retro's music hacking pages list Gunstar Heroes as "SMPS 68k Type 2b"
  (<https://info.sonicretro.org/SCHG:Music_Hacking/Other_Games_and_Data_Locations>). That label
  hasn't been checked against SMPSPlay's descriptions of the variants. The code itself shows the
  Sonic 1 lineage. It differs from Sonic 1's driver in these ways: it asks for the Z80's bus for
  each group of writes instead of once a call, it has a sixth FM music track, pitch envelopes,
  automatic panning, the four-frequency mode and the FF commands, its numbers are rearranged, and
  its special effects are cut off.

## Tools

All under `scratch/sound/`, none tracked:

- `picodrive-ymlog/`: a copy of the patched PicoDrive with one change in `pico/memory.c`. If
  `YMLOG` names a file, it writes a line for every write the 68000 makes to the YM2612, the PSG,
  or the Z80's mailbox (`1FF0`-`1FFF`, `01A6`). Each line holds the video frame, the kind, the
  port, the value, the PC, the two longs on top of the stack (the caller) and `a5` (the track).
  Building it means running `make -f Makefile.libretro platform=unix` in that directory.
- `ymrun.py`: plays a stage with `bot.py`'s player on that core and writes a log.
- `soundtest.py OUTDIR [ROM]`: from a saved stage-select state (`select_pd.state`, which stays
  quiet), requests every sound by writing its number into `F80A`. That is 27 songs for 1,200
  frames each and 86 effects and samples for 240 frames each. It writes a log for each, and takes
  about 4 seconds on 12 cores. Two runs of the original ROM come out identical.
- `regstate.py A B`: compares two logs, or two directories of them, by what they do to the chips.
  It checks the register file at the end of each frame and at each key on/off, the timer, mode
  and DAC writes in order, and the mailbox writes in order. It ignores writes that change
  nothing. This is the proof for A to D: run `soundtest.py` on the original and on the changed
  ROM and compare.
- `redund.py`, `voices.py`, `st_stats.py`: the redundancy figures above.
- `account.py`, `buckets.py`, `hotlist.py`: the cycle figures above, from the profiles.
- `tracks.py`: records which tracks are playing every frame, on BlastEm.
