#!/usr/bin/env python3
"""Assemble the patch's 68000 code.

    tools/asm.py FILE.s...          lists what each file assembles to

The sources in patch/ are assembled with GNU as and linked with GNU ld
(tools/get_binutils.sh fetches them into build/). A source puts code in one of two kinds
of place:

  - new code goes in the ordinary .text section, which is placed in the megabyte added
    after the original ROM, from NEW_CODE up;
  - code that replaces the game's own goes in a section named for the spot, which the
    `replace` macro in patch/defs.inc starts:

        replace 00a382, 10          | ten bytes of the game from 00A382 on

    What's assembled there may be shorter than the length given, and is then filled out
    with nops, but not longer.

assemble() returns the pieces as (address, bytes, length replaced or None, file) and a
table of every symbol's address.
"""
import os
import re
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, 'build', 'm68k-binutils', 'usr')
PATCH = os.path.join(ROOT, 'patch')
OUT = os.path.join(ROOT, 'build', 'patch')
NEW_CODE = 0x100000
REPLACES = re.compile(r'\.at_([0-9a-f]+)_(\d+)$')


def tool(name, *args):
    env = dict(os.environ, LD_LIBRARY_PATH=os.path.join(TOOLS, 'lib', 'x86_64-linux-gnu'))
    program = os.path.join(TOOLS, 'bin', f'm68k-linux-gnu-{name}')
    if not os.path.exists(program):
        sys.exit('the 68000 assembler is missing: run tools/get_binutils.sh')
    done = subprocess.run([program, *args], env=env, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f'{name} failed:\n{done.stderr}')


def sections(path):
    """An ELF file's sections as (name, address, flags, data), and its symbols."""
    data = open(path, 'rb').read()
    shoff, = struct.unpack_from('>I', data, 0x20)
    shentsize, shnum, shstrndx = struct.unpack_from('>HHH', data, 0x2E)
    headers = [struct.unpack_from('>10I', data, shoff + i * shentsize) for i in range(shnum)]

    def text(table, at):
        start = headers[table][4] + at
        return data[start:data.index(b'\0', start)].decode()

    found, symbols = [], {}
    for name, kind, flags, address, offset, size, link, _, _, entsize in headers:
        if kind == 1:                                       # holds bytes of the program
            found.append((text(shstrndx, name), address, flags, data[offset:offset + size]))
        if kind == 2:                                       # the symbol table
            for at in range(offset, offset + size, entsize):
                sym_name, value, _, info, _, index = struct.unpack_from('>IIIBBH', data, at)
                if sym_name and info & 15 < 3 and index:    # not a section or a file name
                    symbols[text(link, sym_name)] = value
    return found, symbols


def assemble(paths):
    os.makedirs(OUT, exist_ok=True)
    objects, placed = [], []
    for path in paths:
        obj = os.path.join(OUT, os.path.basename(path)[:-2] + '.o')
        tool('as', '-m68000', '--register-prefix-optional', '-I', PATCH, '-o', obj, path)
        objects.append(obj)
        for name, _, flags, data in sections(obj)[0]:
            if REPLACES.match(name):
                placed.append(name)
            elif name.startswith('.at_'):
                sys.exit(f"{os.path.basename(path)}: can't place {name}: replace takes six hex digits and a length in decimal")
    if len(placed) != len(set(placed)):
        sys.exit('two pieces of the patch replace the same spot: ' +
                 ' '.join(sorted(n for n in set(placed) if placed.count(n) > 1)))
    script = os.path.join(OUT, 'patch.ld')
    with open(script, 'w') as f:
        f.write('SECTIONS {\n')
        for name in placed:
            f.write(f'  {name} 0x{REPLACES.match(name).group(1)} : {{ *({name}) }}\n')
        f.write(f'  .text 0x{NEW_CODE:x} : {{ *(.text*) *(.rodata*) *(.data*) }}\n')
        f.write('  /DISCARD/ : { *(*) }\n}\n')
    linked = os.path.join(OUT, 'patch.elf')
    tool('ld', '-T', script, '-o', linked, *objects)
    found, symbols = sections(linked)
    pieces = []
    for name, address, flags, data in found:
        m = REPLACES.match(name)
        if m:
            room = int(m.group(2))
            if len(data) > room or (room - len(data)) % 2:
                sys.exit(f'{name}: {len(data)} bytes assembled for a spot of {room}')
            pieces.append((address, data + bytes.fromhex('4e71') * ((room - len(data)) // 2), room))
        elif name == '.text' and data:
            pieces.append((address, data, None))
    return pieces, symbols


if __name__ == '__main__':
    pieces, symbols = assemble(sys.argv[1:])
    for address, data, room in sorted(pieces):
        print(f'{address:06x} {len(data):5} bytes' + (' (replaces the game\'s)' if room else ' (new)'))
    for name, value in sorted(symbols.items(), key=lambda s: s[1]):
        print(f'  {value:06x} {name}')
