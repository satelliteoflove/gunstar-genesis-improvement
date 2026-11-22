#!/usr/bin/env python3
"""Build the patched ROM, or a test ROM, from the original.

    tools/build_rom.py [--only NAME,...] [--without NAME,...] [-o FILE]
    tools/build_rom.py --slow N [-o FILE]
    tools/build_rom.py --meter [--from ROM] [-o FILE]

With no arguments it writes build/gunstar-patched.md: the original game with every piece
of the patch in patch/*.s assembled into it (tools/asm.py). New code goes in space added
after the original megabyte, and the header's size is corrected. --only and --without
choose pieces by file name, so each can be measured and tested apart from the rest.
A piece listed in HELD below is left out unless --only names it.

--slow N writes build/gunstar-slow.md: the original game with a delay of about 10*N
cycles added to every frame's work. It plays the same game with more late frames, which
is what tools/harness/same.py is checked against: a change in timing alone must not show
up as a change in the game.

--meter adds a few instructions that record when each frame's work ended, to the ROM
given with --from, or to the original (build/gunstar-meter.md) if none is given. tools/harness/work.py reads them to give the work done in every
frame of game.

The game adds up the ROM when it starts and stops on a red screen if the sum isn't the one
in the header (000350-00036E), so every ROM built here gets its header's sum corrected.
"""
import argparse
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import romcheck
import asm

# Runs of FF the original leaves unused, as (start, length). The ROM is nearly full.
FREE = [(0x07FB0C, 1268), (0x06359C, 613), (0x0654C6, 314), (0x0BBF2C, 212), (0x0FFF4F, 177)]


def fix_checksum(rom):
    words = (len(rom) - 0x200) // 2
    total = sum(struct.unpack_from(f'>{words}H', rom, 0x200)) & 0xFFFF
    struct.pack_into('>H', rom, 0x18E, total)


def put(rom, address, data, expect=None):
    """Write data at address, checking what was there if expect is given."""
    if expect is not None and bytes(rom[address:address + len(expect)]) != expect:
        raise ValueError(f'{address:06x} does not hold what was expected')
    rom[address:address + len(data)] = data


def slow(rom, turns):
    """Burn about 10 * turns cycles in every finished frame, in place of nothing."""
    spare = FREE[0][0]
    assert all(b == 0xFF for b in rom[spare:spare + 16])
    # 000C14 is the frame's "jsr $3630" (the random number step). Go through a delay first.
    put(rom, 0x000C14, bytes.fromhex('4eb9') + struct.pack('>I', spare), bytes.fromhex('4eb900003630'))
    code = bytes.fromhex('303c') + struct.pack('>H', turns)      # move.w #turns,d0 (d0 is scratch there)
    code += bytes.fromhex('51c8fffe')                            # dbra d0,*
    code += bytes.fromhex('4ef900003630')                        # jmp $3630
    put(rom, spare, code)


METER_LINE, METER_LATE = 0xFF30, 0xFF32      # RAM the game never touches (FF30-FFFF stays zero)


def meter(rom):
    """Make the game note when each frame's work ended, for tools/harness/work.py.

    When a frame is finished (000C2A) the VDP's line counter goes into FFFF30, and every
    vertical blank that lands on unfinished work (000BEA) is counted in the word at FFFF32.
    Together they say how long the frame's work took, to within a scanline (488 cycles),
    on any emulator. It costs each frame about 60 cycles.
    """
    spare = FREE[1][0]
    assert all(b == 0xFF for b in rom[spare:spare + 40])
    end = spare
    code = bytes.fromhex('11f900c00008') + struct.pack('>H', METER_LINE)     # move.b $c00008.l,(line).w
    code += bytes.fromhex('11fc0001f704')                                     # move.b #1,$f704.w
    code += bytes.fromhex('4e75')                                             # rts
    late = spare + len(code)
    code += bytes.fromhex('5278') + struct.pack('>H', METER_LATE)             # addq.w #1,(late).w
    code += bytes.fromhex('46fc2300')                                         # move.w #$2300,sr
    code += bytes.fromhex('4ef900000c88')                                     # jmp $c88 (it returns to 000BF2)
    put(rom, spare, code)
    put(rom, 0x000C2A, bytes.fromhex('4eb9') + struct.pack('>I', end), bytes.fromhex('11fc0001f704'))
    put(rom, 0x000BEA, bytes.fromhex('4eb9') + struct.pack('>I', late) + bytes.fromhex('4e71'),
        bytes.fromhex('46fc230061000098'))


PATCH = os.path.join(ROOT, 'patch')
SIZE = 0x120000                  # the patched ROM: the original megabyte and 128 KB more


def instruction_starts():
    """Addresses where the disassembly has an instruction, if it has been made."""
    path = os.path.join(ROOT, 'disasm', 'gunstar.dis')
    starts = set()
    if os.path.exists(path):
        for line in open(path):
            if len(line) > 8 and line[6:8] == '  ':
                try:
                    starts.add(int(line[:6], 16))
                except ValueError:
                    pass
    return starts


# Pieces that are written but aren't built unless asked for with --only, each with why.
HELD = {
    'sound': "waits on a decision about the game's sample-end bug (docs/bugs.md)",
}


def pieces_named(only=None, without=()):
    names = sorted(f[:-2] for f in os.listdir(PATCH) if f.endswith('.s'))
    for name in list(only or []) + list(without):
        if name not in names:
            sys.exit(f'patch/{name}.s does not exist')
    for name in sorted(HELD):
        if name in names and not (only and name in only):
            print(f'left out: {name} ({HELD[name]})')
    return [n for n in names if (n in only if only else n not in HELD) and n not in without]


def patch(rom, names, quiet=False):
    """Assemble the named pieces into rom, which grows to SIZE. Returns the symbols."""
    pieces, symbols = asm.assemble([os.path.join(PATCH, n + '.s') for n in names])
    starts = instruction_starts()
    rom += b'\xff' * (SIZE - len(rom))
    for address, data, room in sorted(pieces):
        if room is None:
            if address + len(data) > SIZE:
                sys.exit('the new code does not fit in the added space')
        elif starts and (address not in starts or address + room not in starts):
            sys.exit(f'{address:06x}, {room} bytes: does not begin and end on instructions of the game')
        rom[address:address + len(data)] = data
        if not quiet:
            print(f'  {address:06x} {len(data):5} bytes' + (' replaced' if room else ' new'))
    struct.pack_into('>I', rom, 0x1A4, len(rom) - 1)          # the header's last address
    return symbols


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', help='pieces of the patch to build, by file name without .s')
    ap.add_argument('--without', help='pieces to leave out')
    ap.add_argument('--slow', type=int)
    ap.add_argument('--meter', action='store_true')
    ap.add_argument('--from', dest='source', help='the ROM to start from, if not the original')
    ap.add_argument('-o', '--out')
    a = ap.parse_args()
    rom = bytearray(open(a.source or romcheck.find_rom(), 'rb').read())
    symbols = None
    name = 'gunstar-patched.md'
    if a.slow is not None:
        slow(rom, a.slow)
        name = 'gunstar-slow.md'
    elif a.source:
        name = 'gunstar-meter.md'
        if not a.meter:
            sys.exit('--from is for --meter')
    elif a.meter and not a.only and not a.without:
        name = 'gunstar-meter.md'                               # the original with the meter
    else:
        names = pieces_named(a.only.split(',') if a.only else None, a.without.split(',') if a.without else ())
        print('pieces: ' + ' '.join(names))
        symbols = patch(rom, names)
    if a.meter:
        meter(rom)
    fix_checksum(rom)
    out = a.out or os.path.join(ROOT, 'build', name)
    open(out, 'wb').write(rom)
    print(f'wrote {os.path.relpath(out, ROOT)}')
    if symbols:
        # The labels of the new code, for tools/harness/hot.py --symbols.
        with open(os.path.splitext(out)[0] + '.sym', 'w') as f:
            for label, value in sorted(symbols.items(), key=lambda item: item[1]):
                if 0x100000 <= value < SIZE:
                    f.write(f'{value:06x} {label}\n')


if __name__ == '__main__':
    main()
