#!/usr/bin/env python3
"""Measure how much of each frame the game uses, and find the heaviest stretches.

    tools/harness/load.py STAGE FRAMES [--seed N] [--style NAME] [--players 2] [--weapon NAME]
                          [--weapon2 NAME] [--out FILE] [--states DIR] [--section N] [--hurry S]

Needs the profiling core (tools/harness/build_trace_core.sh). The game does a frame's work
in its vertical blank interrupt and then spins in a small loop at 000434 until the next
one. Each turn of that loop is 84 cycles, so counting its turns gives the idle time, and
the rest of the frame's 127,856 cycles is work. A frame with no idle time at all ran late.

Prints, second by second, the late frames and the work done for each frame the game
finished. Idle time alone would mislead here: a frame that runs a little over spends most of
the next video frame idle, so a bad second can look half empty. --out writes "frame finished idle-cycles" for every
frame. --states saves the machine every 5 seconds into DIR (which holds the game's memory,
so use scratch/), so that a heavy stretch can be played again under the profiler.
--section and --hurry are as for bot.py.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

FRAME = 127856                  # 68000 cycles in an NTSC frame: 262 lines of 488
IDLE_LOOP, IDLE_TURN = 0x43E, 84
STYLES = bot.STYLES


def measure(stage, frames, seed=1, style='mixed', out=None, states=None, quiet=False,
            players=1, weapon=0, weapon2=None, section=0, hurry_every=0):
    g = bot.begin(stage, 'trace', players, weapon, weapon2, section=section)
    rnd = random.Random(seed)
    rows = []
    last = {'idle': g.hits(IDLE_LOOP)[0][0], 'done': g.done}

    def each_frame():
        idle, done = g.hits(IDLE_LOOP)[0][0], g.done
        rows.append((g.video, (done - last['done']) & 0xFFFF, (idle - last['idle']) * IDLE_TURN, g.screen))
        last['idle'], last['done'] = idle, done

    if states:
        os.makedirs(states, exist_ok=True)
    for second in range(frames // 60):
        if states and second % 5 == 0:
            g.save(os.path.join(states, f'{second:04d}.state'))
        if hurry_every and second and second % hurry_every == 0 and g.screen == bot.PLAYING:
            bot.hurry(g)
        bot.second_of_play(g, rnd, style, each_frame=each_frame)
    g.close()
    if out:
        with open(out, 'w') as f:
            for row in rows:
                f.write('%d %d %d %x\n' % row)
    if not quiet:
        report(rows)
    return rows


def report(rows):
    """Second by second: late frames, and the work done for each frame the game finished."""
    print('second  late  work a finished frame, as a share of a video frame')
    for start in range(0, len(rows) - 59, 60):
        chunk = rows[start:start + 60]
        finished = sum(r[1] for r in chunk)
        busy = sum(FRAME - min(r[2], FRAME) for r in chunk)
        print(f'{start // 60:6} {60 - finished:5} {100 * busy / max(finished, 1) / FRAME:6.0f}%')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stage', type=int)
    ap.add_argument('frames', type=int)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--style', default='mixed', choices=sorted(STYLES))
    ap.add_argument('--out')
    ap.add_argument('--states')
    ap.add_argument('--players', type=int, default=1, choices=(1, 2))
    ap.add_argument('--weapon', default='force', help='force, lightning, chaser or flame; or a pair such as flame+chaser')
    ap.add_argument('--weapon2', choices=bot.WEAPONS)
    ap.add_argument('--section', type=int, default=0)
    ap.add_argument('--hurry', type=int, default=0, help='S: cut vitality by a third every S seconds')
    a = ap.parse_args()
    measure(a.stage, a.frames, a.seed, a.style, a.out, a.states, players=a.players,
            weapon=bot.weapon_pair(a.weapon) if '+' in a.weapon else bot.WEAPONS.index(a.weapon),
            weapon2=bot.WEAPONS.index(a.weapon2) if a.weapon2 else None,
            section=a.section, hurry_every=a.hurry)


if __name__ == '__main__':
    main()
