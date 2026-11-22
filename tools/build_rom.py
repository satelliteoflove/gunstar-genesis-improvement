#!/usr/bin/env python3
"""Build a changed ROM from the original.

    tools/build_rom.py --slow N [-o FILE]

There's no patch yet, so for now this only builds test ROMs. --slow N writes
build/gunstar-slow.md: the original game with a delay of about 10*N cycles added to every
frame's work. It plays the same game with more late frames, which is what
tools/harness/same.py is checked against: a change in timing alone must not show up as a
change in the game.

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slow', type=int)
    ap.add_argument('-o', '--out')
    a = ap.parse_args()
    if a.slow is None:
        sys.exit(__doc__)
    rom = bytearray(open(romcheck.find_rom(), 'rb').read())
    slow(rom, a.slow)
    fix_checksum(rom)
    out = a.out or os.path.join(ROOT, 'build', 'gunstar-slow.md')
    open(out, 'wb').write(rom)
    print(f'wrote {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main()
