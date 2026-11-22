#!/usr/bin/env python3
"""Disassemble a stretch of the ROM straight through, wherever it is.

    tools/peek.py [-p] ADDRESS [COUNT]

Prints COUNT instructions (40 unless given) starting at the hex ADDRESS. Unlike
tools/disasm.py it doesn't follow the code, so it can look at places nothing was seen to
reach, and it will happily print data as if it were instructions. `tools/peek.py -d ADDRESS
[BYTES]` prints bytes as hex instead. `-p` first looks at the patched ROM in build/, not
the original.
"""
import os
import sys

from capstone import CS_ARCH_M68K, CS_MODE_BIG_ENDIAN, CS_MODE_M68K_000, Cs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    path = os.path.join(ROOT, 'Gunstar Heroes (USA).md')
    if args[0] == '-p':
        args, path = args[1:], os.path.join(ROOT, 'build', 'gunstar-patched.md')
    rom = open(path, 'rb').read()
    if args[0] == '-d':
        at, count = int(args[1], 16), int(args[2]) if len(args) > 2 else 64
        for row in range(at, at + count, 16):
            print(f'{row:06x}  {rom[row:min(row + 16, at + count)].hex(" ")}')
        return
    at, count = int(args[0], 16), int(args[1]) if len(args) > 1 else 40
    md = Cs(CS_ARCH_M68K, CS_MODE_BIG_ENDIAN | CS_MODE_M68K_000)
    for _ in range(count):
        ins = next(md.disasm(rom[at:at + 10], at, 1), None)
        if ins is None:
            print(f'{at:06x}  {rom[at:at + 2].hex():<20} (not an instruction)')
            at += 2
            continue
        print(f'{at:06x}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}')
        at += ins.size


if __name__ == '__main__':
    main()
