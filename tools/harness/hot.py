#!/usr/bin/env python3
"""Show where the 68000's time goes in a profile, routine by routine.

    tools/harness/hot.py PROFILE [--less PROFILE] [--top N] [--frames N] [--inside HEX] [--symbols FILE]

PROFILE is "address executions cycles" a line, as bot.py --prof and the runner's prof
command write. --less takes an earlier profile of the same run away first, leaving just the
stretch between the two; with no --less, a file of the same name with "0" added is used if
there is one, which is what bot.py --prof leaves for the start of the stage. Routines come from disasm/routines.txt, so run tools/disasm.py
first. The idle loop at 000434 is shown apart. With --frames, cycles are also given per
frame. --inside lists the instructions of one routine with their counts.

A profile of a patched ROM has time in the patch's own code, from 100000 up, which the
disassembly knows nothing of. --symbols takes the .sym file tools/build_rom.py writes
beside the ROM, and the patch's code is then shown label by label, with the labels' names.
"""
import argparse
import bisect
import collections
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IDLE = ((0x434, 0x43F), (0x2506, 0x250D), (0x252A, 0x252B))


def read(path):
    rows = {}
    for line in open(path):
        address, hits, cycles = line.split()
        rows[int(address, 16)] = (int(hits), int(cycles))
    return rows


def routine_starts():
    return [int(line.split()[0], 16) for line in open(os.path.join(ROOT, 'disasm', 'routines.txt'))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('profile')
    ap.add_argument('--less')
    ap.add_argument('--top', type=int, default=40)
    ap.add_argument('--frames', type=int)
    ap.add_argument('--inside')
    ap.add_argument('--symbols')
    a = ap.parse_args()
    rows = read(a.profile)
    if not a.less and os.path.exists(a.profile + '0'):
        a.less = a.profile + '0'
    if a.less:
        for address, (hits, cycles) in read(a.less).items():
            h, c = rows.get(address, (0, 0))
            rows[address] = (h - hits, c - cycles)
        rows = {k: v for k, v in rows.items() if v[0] > 0}
    starts = routine_starts()
    labels = {}
    if a.symbols:
        for line in open(a.symbols):
            address, label = line.split()
            labels.setdefault(int(address, 16), label)
        starts = sorted(set(starts) | set(labels))
    if a.inside:
        start = int(a.inside, 16)
        end = starts[bisect.bisect_right(starts, start)] if bisect.bisect_right(starts, start) < len(starts) else 1 << 24
        text = {}
        for line in open(os.path.join(ROOT, 'disasm', 'gunstar.dis')):
            if len(line) > 8 and line[6:8] == '  ':
                try:
                    text[int(line[:6], 16)] = line[28:].strip()
                except ValueError:
                    pass
        for address in sorted(k for k in rows if start <= k < end):
            hits, cycles = rows[address]
            print(f'{address:06x} {hits:10} {cycles:12}  {text.get(address, "")}')
        return
    per, calls = collections.Counter(), {}
    idle = total = 0
    for address, (hits, cycles) in rows.items():
        total += cycles
        if any(low <= address <= high for low, high in IDLE):
            idle += cycles
            continue
        if address >= 0xE00000:
            name = 0xFF0000
        else:
            name = starts[max(bisect.bisect_right(starts, address) - 1, 0)]
        per[name] += cycles
        if address == name:
            calls[name] = hits
    busy = total - idle
    print(f'total {total} cycles, idle {100 * idle / total:.1f}%, busy {busy}' +
          (f' = {busy / a.frames:.0f} a frame' if a.frames else ''))
    running = 0
    for name, cycles in per.most_common(a.top):
        running += cycles
        each = f'{cycles / a.frames:9.0f}/frame' if a.frames else ''
        label = 'code in RAM' if name == 0xFF0000 else f'{name:06x}'
        print(f'  {label:>11} {100 * cycles / busy:5.1f}%  (running {100 * running / busy:5.1f}%) '
              f'{each}  calls {calls.get(name, 0)}' + (f'  {labels[name]}' if name in labels else ''))


if __name__ == '__main__':
    main()
