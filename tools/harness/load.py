#!/usr/bin/env python3
"""Measure how much of each frame the game uses, and find the heaviest stretches.

    tools/harness/load.py STAGE FRAMES [--seed N] [--style NAME] [--out FILE] [--states DIR]

Needs the profiling core (tools/harness/build_trace_core.sh). The game does a frame's work
in its vertical blank interrupt and then spins in a small loop at 000434 until the next
one. Each turn of that loop is 84 cycles, so counting its turns gives the idle time, and
the rest of the frame's 127,856 cycles is work. A frame with no idle time at all ran late.

Prints the load second by second. --out writes "frame finished idle-cycles" for every
frame. --states saves the machine every 5 seconds into DIR (which holds the game's memory,
so use scratch/), so that a heavy stretch can be played again under the profiler.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunstar import Gunstar, PLAYING
import bot

FRAME = 127856                  # 68000 cycles in an NTSC frame: 262 lines of 488
IDLE_LOOP, IDLE_TURN = 0x43E, 84
STYLES = bot.STYLES


def measure(stage, frames, seed=1, style='mixed', out=None, states=None, quiet=False):
    g = Gunstar(core=bot.CORES['trace'])
    g.start(stage)
    rnd = random.Random(seed)
    rows = []
    idle_before = g.hits(IDLE_LOOP)[0][0]
    if states:
        os.makedirs(states, exist_ok=True)
    for second in range(frames // 60):
        if states and second % 5 == 0:
            g.save(os.path.join(states, f'{stage}_{style}_{seed}_{second:04d}.state'))
        buttons = rnd.choice(STYLES[style])
        for _ in range(60):
            done = g.done
            g.step(1, buttons)
            idle = g.hits(IDLE_LOOP)[0][0]
            rows.append((g.video, (g.done - done) & 0xFFFF, (idle - idle_before) * IDLE_TURN, g.screen))
            idle_before = idle
        if g.screen == PLAYING:
            g.poke(bot.VITALITY + 1, 100)
        else:
            g.press('START', 4, 26)
    g.close()
    if out:
        with open(out, 'w') as f:
            for row in rows:
                f.write('%d %d %d %x\n' % row)
    if not quiet:
        report(rows)
    return rows


def report(rows):
    print('second  late  load: mean  worst frame')
    for start in range(0, len(rows) - 59, 60):
        chunk = rows[start:start + 60]
        late = 60 - sum(r[1] for r in chunk)
        loads = [1 - min(r[2], FRAME) / FRAME for r in chunk]
        print(f'{start // 60:6} {late:5} {100 * sum(loads) / 60:10.0f}% {100 * max(loads):6.0f}%')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stage', type=int)
    ap.add_argument('frames', type=int)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--style', default='mixed', choices=sorted(STYLES))
    ap.add_argument('--out')
    ap.add_argument('--states')
    a = ap.parse_args()
    measure(a.stage, a.frames, a.seed, a.style, a.out, a.states)


if __name__ == '__main__':
    main()
