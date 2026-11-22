#!/usr/bin/env python3
"""Disassemble the ROM by following its code.

    tools/disasm.py [--entry HEX]... [--entries FILE] [--prof FILE]...

Writes disasm/gunstar.dis and disasm/routines.txt, which git ignores, since they are the
game's code. Code is found three ways:

  - from the 68000's vectors, following branches and calls;
  - from jump tables it can recognize: a table of long addresses, or of word offsets,
    read with (pc,dN.w) just before a jmp or jsr through a register;
  - from every address a profile says was run (--prof, as tools/harness/bot.py --prof
    writes them). Most of the game is reached through pointers in data, so this is
    where most of it comes from. `tools/entries.txt` lists entry points found by reading
    and is read by default: "ADDRESS [NAME]" a line, or "table ADDRESS COUNT PREFIX" for
    a table of long addresses that no instruction names, with # for comments.

Anything not reached is left out and shows as a gap. routines.txt lists each routine
(anything called with bsr or jsr, or a jump table's target) with its size and callers.
"""
import argparse
import collections
import os
import re
import struct

from capstone import CS_ARCH_M68K, CS_MODE_BIG_ENDIAN, CS_MODE_M68K_000, Cs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'Gunstar Heroes (USA).md')
ENDS = {'rts', 'rte', 'rtr', 'illegal', 'stop'}
TARGET = re.compile(r'\$([0-9a-f]+)(?:\.[wl])?$')
PC_TARGET = re.compile(r'\$([0-9a-f]+)\(pc\)$')
TABLE_LONG = re.compile(r'movea?\.l \$([0-9a-f]+)\(pc, (d\d)\.w\), (a\d)$')
TABLE_WORD = re.compile(r'move\.w \$([0-9a-f]+)\(pc, (d\d)\.w\), (d\d)$')
JUMP_WORD = re.compile(r'(jmp|jsr) \$([0-9a-f]+)\(pc, (d\d)\.w\)$')
JUMP_REG = re.compile(r'(jmp|jsr) \((a\d)\)$')


def target_of(ins):
    """The address a branch goes to, if it's written in the instruction."""
    ops = ins.op_str.strip()
    m = TARGET.search(ops) or PC_TARGET.fullmatch(ops)     # capstone has already added the PC
    return int(m.group(1), 16) if m else None


class Disassembly:
    def __init__(self, rom):
        self.rom = rom
        self.md = Cs(CS_ARCH_M68K, CS_MODE_BIG_ENDIAN | CS_MODE_M68K_000)
        self.code = {}
        self.labels = {}
        self.callers = collections.defaultdict(set)
        self.tables = {}                        # table address -> (kind, [targets])
        self.stack = []

    def add(self, address, label=None, caller=None):
        if not 0x200 <= address < len(self.rom) or address & 1:
            return
        if label and (address not in self.labels or self.labels[address].startswith('loc_')):
            self.labels[address] = label
        if caller is not None:
            self.callers[address].add(caller)
        if address not in self.code:
            self.stack.append(address)

    def table_long(self, table, user):
        """A table of long addresses. It ends at the first entry that can't be code."""
        targets, at = [], table
        while at + 4 <= len(self.rom) and at not in self.code:
            value = struct.unpack_from('>I', self.rom, at)[0]
            if not 0x200 <= value < len(self.rom) or value & 1:
                break
            if targets and at in (t for t in targets):      # the table has run into its own code
                break
            targets.append(value)
            at += 4
            if len(targets) >= 256:
                break
        # A table is usually followed by its first target, or by other code.
        nearest = min((t for t in targets if t > table), default=None)
        if nearest is not None:
            targets = targets[:max(1, (nearest - table) // 4)]
        self.tables[table] = ('long', targets)
        for t in targets:
            self.add(t, f'sub_{t:06x}', user)

    def table_word(self, table, base, user):
        """A table of word offsets from base."""
        targets, at = [], table
        limit = None
        while at + 2 <= len(self.rom) and (limit is None or at < limit) and len(targets) < 256:
            offset = struct.unpack_from('>h', self.rom, at)[0]
            value = base + offset
            if not 0x200 <= value < len(self.rom) or value & 1 or abs(offset) > 0x4000:
                break
            targets.append(value)
            if value > table:
                limit = value if limit is None else min(limit, value)
            at += 2
        self.tables[table] = ('word', targets)
        for t in targets:
            self.add(t, f'sub_{t:06x}', user)

    def run(self):
        while self.stack:
            pc = self.stack.pop()
            recent = collections.deque(maxlen=6)
            while pc not in self.code and 0 <= pc < len(self.rom) - 1 and not pc & 1:
                ins = next(self.md.disasm(self.rom[pc:pc + 10], pc, 1), None)
                if ins is None:
                    break
                self.code[pc] = ins
                text = f'{ins.mnemonic} {ins.op_str}'.strip()
                recent.append((pc, text))
                base = ins.mnemonic.split('.')[0]
                is_branch = base in ('bra', 'bsr', 'jmp', 'jsr') or base.startswith('db') or (
                    base[0] == 'b' and base not in ('bchg', 'bclr', 'bset', 'btst', 'bkpt', 'bfchg', 'bfclr'))
                if is_branch:
                    t = target_of(ins)
                    if t is not None and t < len(self.rom):
                        call = base in ('bsr', 'jsr')
                        self.add(t, f'{"sub" if call else "loc"}_{t:06x}', pc if call else None)
                    self.find_table(recent, text, pc)
                if base in ('bra', 'jmp') or base in ENDS:
                    break
                pc += ins.size

    def find_table(self, recent, text, pc):
        m = JUMP_REG.fullmatch(text)
        if m:
            for _, earlier in list(recent)[-5:-1]:
                t = TABLE_LONG.fullmatch(earlier)
                if t and t.group(3) == m.group(2):
                    self.table_long(int(t.group(1), 16), pc)
            return
        m = JUMP_WORD.fullmatch(text)
        if m:
            base = int(m.group(2), 16)
            for _, earlier in list(recent)[-4:-1]:
                t = TABLE_WORD.fullmatch(earlier)
                if t and t.group(3) == m.group(3):
                    self.table_word(int(t.group(1), 16), base, pc)

    def routines(self):
        """Routine starts: anything called, or named by a table or as an entry."""
        return sorted(a for a, name in self.labels.items() if not name.startswith('loc_') and a in self.code)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--entry', action='append', default=[])
    ap.add_argument('--entries', default=os.path.join(ROOT, 'tools', 'entries.txt'))
    ap.add_argument('--prof', action='append', nargs='+', default=[])
    args = ap.parse_args()
    rom = open(ROM, 'rb').read()
    d = Disassembly(rom)
    vectors = struct.unpack('>64I', rom[:256])
    for i, v in enumerate(vectors):
        if i >= 1:
            d.add(v, f'vector_{i}')
    for e in args.entry:
        d.add(int(e, 16), f'sub_{int(e, 16):06x}')
    if args.entries and os.path.exists(args.entries):
        for line in open(args.entries):
            fields = line.split('#')[0].split()
            if fields and fields[0] == 'table':         # table ADDRESS COUNT PREFIX: long addresses
                table, count, prefix = int(fields[1], 16), int(fields[2]), fields[3]
                targets = [struct.unpack_from('>I', rom, table + 4 * i)[0] for i in range(count)]
                d.tables[table] = ('long', targets)
                for i, t in enumerate(targets):
                    d.add(t, f'{prefix}_{i * 4:03x}', table)
            elif fields:
                address = int(fields[0], 16)
                d.add(address, fields[1] if len(fields) > 1 else f'sub_{address:06x}')
    d.run()
    static = len(d.code)
    ran = set()
    for path in (path for group in args.prof for path in group):
        for line in open(path):
            address = int(line.split()[0], 16)
            if address < len(rom):
                ran.add(address)
    for address in sorted(ran):
        if address not in d.code:
            d.add(address, f'ran_{address:06x}')
            d.run()
    os.makedirs(os.path.join(ROOT, 'disasm'), exist_ok=True)
    out = os.path.join(ROOT, 'disasm', 'gunstar.dis')
    last = None
    with open(out, 'w') as f:
        for pc in sorted(d.code):
            ins = d.code[pc]
            if last is not None and pc != last:
                if pc > last:
                    f.write(f'\n; ---- gap of {pc - last} bytes at {last:06x} ----\n')
                else:
                    f.write(f'\n; ---- overlaps the instruction before by {last - pc} bytes ----\n')
            if pc in d.labels:
                called = sorted(d.callers.get(pc, ()))
                note = f'    ; from {" ".join(f"{c:06x}" for c in called[:8])}{" ..." if len(called) > 8 else ""}' if called else ''
                f.write(f'\n{d.labels[pc]}:{note}\n')
            if pc in d.tables:
                pass
            f.write(f'{pc:06x}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}\n')
            last = pc + ins.size
    starts = d.routines()
    with open(os.path.join(ROOT, 'disasm', 'routines.txt'), 'w') as f:
        ordered = sorted(d.code)
        for i, start in enumerate(starts):
            end = starts[i + 1] if i + 1 < len(starts) else len(rom)
            size = sum(d.code[a].size for a in ordered if start <= a < end)
            called = sorted(d.callers.get(start, ()))
            f.write(f'{start:06x} {d.labels[start]:<16} {size:6} callers {len(called):3}: '
                    f'{" ".join(f"{c:06x}" for c in called[:12])}\n')
    with open(os.path.join(ROOT, 'disasm', 'tables.txt'), 'w') as f:
        for table in sorted(d.tables):
            kind, targets = d.tables[table]
            f.write(f'{table:06x} {kind} {" ".join(f"{t:06x}" for t in targets)}\n')
    size = sum(i.size for i in d.code.values())
    print(f'{len(d.code)} instructions, {size} bytes of {len(rom)} reached ({static} instructions without the '
          f'profiles); {len(starts)} routines, {len(d.tables)} jump tables; wrote {os.path.relpath(out, ROOT)}')
    missed = sorted(a for a in ran if a not in d.code)
    if missed:
        print(f'{len(missed)} addresses in the profiles are not instruction starts here:',
              ' '.join(f'{a:06x}' for a in missed[:10]))
    print('vectors of interest:', ' '.join(f'{n}={vectors[i]:06x}' for n, i in
                                           (('reset', 1), ('hblank', 28), ('vblank', 30))))


if __name__ == '__main__':
    main()
