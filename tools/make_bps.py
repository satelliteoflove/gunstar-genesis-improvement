#!/usr/bin/env python3
"""Make a BPS patch that turns the original ROM into the patched one, and check it.

    tools/make_bps.py [PATCHED_ROM] [-o FILE]

Writes build/Gunstar-Heroes-Genesis-Improvement-vVERSION.bps (the release's file name)
from build/gunstar-patched.md unless told otherwise. The patch holds only what differs: stretches that are the same in both ROMs
are copied from the original by whoever applies it, so none of the game is in the file.
After writing it, the patch is applied to the original here and the result compared with
the patched ROM.

The format (byuu's BPS): "BPS1", then the sizes of the source, the target and the
metadata as variable-length numbers, then actions, then the CRC32 of the source, of the
target and of the patch so far. This writes three kinds of action: SourceRead (the same
bytes at the same place in the source), TargetRead (bytes given in the patch), and
TargetCopy from one byte back, which repeats a byte and keeps the added megabyte's
padding from taking any room.
"""
import argparse
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import romcheck

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_READ, TARGET_READ, SOURCE_COPY, TARGET_COPY = range(4)
VERSION = '1.1'     # the release this build is; it's in the patch's file name
RUN = 16            # repeat a byte with TargetCopy from this many up
SAME = 8            # a matching stretch shorter than this isn't worth breaking a TargetRead for


def number(value):
    out = bytearray()
    while True:
        low = value & 0x7F
        value >>= 7
        if value == 0:
            out.append(0x80 | low)
            return bytes(out)
        out.append(low)
        value -= 1


def make(source, target):
    out = bytearray(b'BPS1' + number(len(source)) + number(len(target)) + number(0))
    pending = bytearray()           # bytes waiting to go out as one TargetRead

    def flush():
        if pending:
            out.extend(number((len(pending) - 1) << 2 | TARGET_READ) + pending)
            pending.clear()

    at = 0
    copied_to = 0                   # where the last TargetCopy stopped reading; offsets are from there
    while at < len(target):
        same = 0
        while at + same < len(target) and at + same < len(source) and source[at + same] == target[at + same]:
            same += 1
        if same >= SAME or (same and at + same == len(target)):
            flush()
            out.extend(number((same - 1) << 2 | SOURCE_READ))
            at += same
            continue
        run = 1
        while at + run < len(target) and target[at + run] == target[at]:
            run += 1
        if run >= RUN:
            # Give the first byte, then copy it forward: each byte copied is the one before.
            pending.append(target[at])
            flush()
            move = at - copied_to
            out.extend(number((run - 2) << 2 | TARGET_COPY) + number(abs(move) << 1 | (move < 0)))
            copied_to = at + run - 1
            at += run
            continue
        pending.append(target[at])
        at += 1
    flush()
    out.extend(zlib.crc32(source).to_bytes(4, 'little') + zlib.crc32(target).to_bytes(4, 'little'))
    out.extend(zlib.crc32(bytes(out)).to_bytes(4, 'little'))
    return bytes(out)


def apply(source, patch):
    """Apply a BPS patch, checking its three checksums."""
    if patch[:4] != b'BPS1' or zlib.crc32(patch[:-4]) != int.from_bytes(patch[-4:], 'little'):
        raise ValueError('not a BPS patch, or damaged')
    at = 4

    def read():
        nonlocal at
        value, shift = 0, 1
        while True:
            byte = patch[at]
            at += 1
            value += (byte & 0x7F) * shift
            if byte & 0x80:
                return value
            shift <<= 7
            value += shift

    source_size, target_size, metadata = read(), read(), read()
    at += metadata
    if source_size != len(source) or zlib.crc32(source) != int.from_bytes(patch[-12:-8], 'little'):
        raise ValueError('the patch is for a different ROM')
    target = bytearray()
    source_at = target_at = 0
    while at < len(patch) - 12:
        word = read()
        kind, length = word & 3, (word >> 2) + 1
        if kind == SOURCE_READ:
            target.extend(source[len(target):len(target) + length])
        elif kind == TARGET_READ:
            target.extend(patch[at:at + length])
            at += length
        else:
            offset = read()
            offset = -(offset >> 1) if offset & 1 else offset >> 1
            if kind == SOURCE_COPY:
                source_at += offset
                target.extend(source[source_at:source_at + length])
                source_at += length
            else:
                target_at += offset
                for _ in range(length):
                    target.append(target[target_at])
                    target_at += 1
    if len(target) != target_size or zlib.crc32(bytes(target)) != int.from_bytes(patch[-8:-4], 'little'):
        raise ValueError('the patch did not give the ROM it says it should')
    return bytes(target)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom', nargs='?', default=os.path.join(ROOT, 'build', 'gunstar-patched.md'))
    ap.add_argument('-o', '--out', default=os.path.join(ROOT, 'build', f'Gunstar-Heroes-Genesis-Improvement-v{VERSION}.bps'))
    a = ap.parse_args()
    source = open(romcheck.find_rom(), 'rb').read()
    target = open(a.rom, 'rb').read()
    patch = make(source, target)
    if apply(source, patch) != target:
        sys.exit('the patch does not rebuild the ROM')
    open(a.out, 'wb').write(patch)
    print(f'wrote {os.path.relpath(a.out, ROOT)}: {len(patch)} bytes; applied to the original it gives '
          f'{os.path.basename(a.rom)} exactly (CRC32 {zlib.crc32(target):08X})')


if __name__ == '__main__':
    main()
