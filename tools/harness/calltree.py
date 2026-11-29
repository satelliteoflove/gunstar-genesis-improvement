#!/usr/bin/env python3
"""Show the game's time as a tree of calls, each with the cycles spent inside it.

    tools/harness/calltree.py CALLS [--less CALLS] [--frames N] [--root HEX] [--depth N]
                              [--min PERCENT] [--flat] [--sites]

CALLS is "parent site routine calls cycles" a line, as the runner's calls command writes
with the profiling core: how often routine was called from site while inside parent, and
the cycles spent in those calls, callees included. A routine reached with a jmp counts as
part of the one that jumped to it. --less takes an earlier dump of the same run away first.
With no --less, a file of the same name with "0" added is used if there is one, which is
what bot.py --prof leaves behind for the start of the stage.

The tree starts at the vertical blank interrupt (000bb2) unless --root says otherwise.
--sites keeps calls of one routine from different places apart. --flat lists
routines by their total time instead, wherever they are called from. Percentages are of
the root, and with --frames the cycles are per frame (a frame is 127,856).
"""
import argparse
import collections
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(path):
    edges = {}
    for line in open(path):
        parent, site, routine, calls, cycles = line.split()
        edges[(int(parent, 16), int(site, 16), int(routine, 16))] = (int(calls), int(cycles))
    return edges


def load(path, less=None):
    edges = read(path)
    less = less or (path + '0' if os.path.exists(path + '0') else None)
    if less:
        for key, (calls, cycles) in read(less).items():
            c, y = edges.get(key, (0, 0))
            edges[key] = (c - calls, y - cycles)
        edges = {k: v for k, v in edges.items() if v[0] > 0}
    return edges


def names():
    """Names given to routines in docs/routines.txt, if any: "address name" a line."""
    found = {}
    path = os.path.join(ROOT, 'docs', 'routines.txt')
    if os.path.exists(path):
        for line in open(path):
            fields = line.split('#')[0].split()
            if len(fields) >= 2:
                found[int(fields[0], 16)] = fields[1]
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('calls')
    ap.add_argument('--less')
    ap.add_argument('--frames', type=int)
    ap.add_argument('--root', default='bb2')
    ap.add_argument('--depth', type=int, default=6)
    ap.add_argument('--min', type=float, default=0.5)
    ap.add_argument('--flat', action='store_true')
    ap.add_argument('--sites', action='store_true')
    a = ap.parse_args()
    edges = load(a.calls, a.less)
    named = names()
    children = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    total = collections.defaultdict(lambda: [0, 0])
    for (parent, site, routine), (calls, cycles) in edges.items():
        key = (site, routine) if a.sites else routine
        children[parent][key][0] += calls
        children[parent][key][1] += cycles
        total[routine][0] += calls
        total[routine][1] += cycles
    root = int(a.root, 16)
    whole = total[root][1] or 1
    per = (lambda c: f'{c / a.frames:9.0f}') if a.frames else (lambda c: f'{c:13}')

    def label(r):
        return f'{r:06x}' + (f' {named[r]}' if r in named else '')

    if a.flat:
        print(f'{"cycles":>13}  share   calls  routine')
        for routine, (calls, cycles) in sorted(total.items(), key=lambda kv: -kv[1][1]):
            if 100 * cycles / whole < a.min:
                break
            print(f'{per(cycles)} {100 * cycles / whole:5.1f}% {calls:8}  {label(routine)}')
        return

    def show(key, calls, cycles, depth, seen):
        site, routine = key if isinstance(key, tuple) else (None, key)
        at = f'  (at {site:06x})' if site is not None else ''
        print(f'{per(cycles)} {100 * cycles / whole:5.1f}% {calls:8}  {"  " * depth}{label(routine)}{at}')
        if depth >= a.depth or routine in seen:
            return
        kids = sorted(children.get(routine, {}).items(), key=lambda kv: -kv[1][1])
        for kid, (c, y) in kids:
            if 100 * y / whole >= a.min:
                show(kid, c, y, depth + 1, seen | {routine})

    print(f'{"cycles":>13}  share   calls  routine')
    show(root, *total[root], 0, frozenset())


if __name__ == '__main__':
    main()
