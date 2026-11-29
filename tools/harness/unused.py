#!/usr/bin/env python3
"""Find RAM the game doesn't use, and check that a stretch of it really is unused.

    tools/harness/unused.py scan [--frames N]
    tools/harness/unused.py check START END [START END ...] [--frames N] [--sections]

The patch needs a little RAM of its own, and it has to be RAM the game neither reads nor
writes.

`scan` plays every stage two ways (as tools/harness/same.py does, but from switching the
machine on, so the menus are covered too) and lists the stretches of RAM of 16 bytes or
more that were zero the whole time.

`check` is the stronger test for one stretch or several, each START to END inclusive, in
hex. For each stage (or, with --sections, each of the 66 sections sections.py lists) it
starts two runs of the original game from one saved state, fills the stretch
with a pattern in the second, and plays both with the same buttons. If the game reads the
stretch, the second run goes differently somewhere and its memory or video memory stops
matching the first; if the game writes it, the pattern is damaged. Either is reported.
"""
import argparse
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunstar import Gunstar, PLAYING
import bot
import same

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WAYS = [(2, 'flame', 'right', 1), (1, 'force', 'mixed', 3)]      # players, weapon, style, seed
PATTERN = bytes([0xA5, 0x5A, 0xC3, 0x3C])


def scan_one(job):
    stage, (players, weapon, style, seed), frames = job
    used = bytearray(0x10000)
    g = Gunstar(core=bot.CORES['blastem'])

    def note():
        ram = g.ram
        for i in range(0, 0x10000, 256):
            page = ram[i:i + 256]
            if any(page):
                for j, b in enumerate(page):
                    if b:
                        used[i + j] = 1

    step = g.step

    def watched(n=1, buttons=''):                # look at RAM at least every 8 frames on the way in
        while n > 0:
            step(min(n, 8), buttons)
            n -= 8
            note()
        return g
    g.step = watched
    g.start(stage, weapon=bot.WEAPONS.index(weapon), players=players)
    g.step = step
    rnd = random.Random(seed)
    for frame in range(frames):
        if frame % 60 == 0:
            buttons = rnd.choice(bot.STYLES[style])
            buttons2 = rnd.choice(bot.STYLES[style]) if players == 2 else ''
            for player in (bot.VITALITY, bot.VITALITY2):
                g.poke(player + 1, 100)
        g.both(1, buttons, buttons2)
        if frame % 4 == 0:
            note()
        if g.screen != PLAYING:
            break
    g.close()
    return bytes(used)


def check_one(job):
    stage, section, (players, weapon, style, seed), frames, ranges = job
    mine = [x for start, end in ranges for x in range(start, end + 1)]
    a = argparse.Namespace(stage=stage, section=section, core_a='blastem', players=players, weapon=weapon,
                           rom_a=None, frames=frames, seed=seed, style=style, no_video=False, mortal=False)
    state = os.path.join(ROOT, 'scratch', 'same', f'unused_{os.getpid()}.state')
    same.starting_state(a, state)
    runs = []
    for fill in (False, True):
        g = Gunstar(core=bot.CORES['blastem'])
        g.step(2)
        g.load(state)
        if fill:
            for address in mine:
                g._answer(f'poke {address | 0xFF0000:x} {PATTERN[address % 4]:x}')
        first = g.done
        seen = []
        for _ in range(frames):
            rnd = random.Random(seed * 100003 + ((g.done - first) & 0xFFFF) // 60)
            buttons = rnd.choice(bot.STYLES[style])
            buttons2 = rnd.choice(bot.STYLES[style]) if players == 2 else ''
            g.both(1, buttons, buttons2)
            seen.append((g.ram, b''.join(g.vdp()) if len(seen) % 4 == 0 else None))
        runs.append(seen)
        g.close()
    os.remove(state)
    problems = []
    filled = set(mine)
    for i, ((ram_a, video_a), (ram_b, video_b)) in enumerate(zip(*runs)):
        where = [x for x in mine if ram_b[x] != PATTERN[x % 4]]
        if where:
            problems.append(f'written by frame {i}: ' + ' '.join(f'{x:04X}' for x in where[:8]))
            break
        if ram_a != ram_b or video_a != video_b:
            where = [x for x in range(0x10000) if ram_a[x] != ram_b[x] and x not in filled]
            if where or video_a != video_b:
                problems.append(f'the game went differently by frame {i}: ' +
                                (' '.join(f'{x:04X}' for x in where[:8]) or 'video memory'))
                break
    return stage, section, players, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=('scan', 'check'))
    ap.add_argument('ranges', nargs='*', help='START END pairs, hex')
    ap.add_argument('--frames', type=int, default=3600)
    ap.add_argument('--sections', action='store_true', help='check: from every section, not only stage starts')
    a = ap.parse_args()
    jobs = [(stage, way, a.frames) for stage in range(7) for way in WAYS]
    with ProcessPoolExecutor(max_workers=min(14, os.cpu_count() or 4)) as pool:
        if a.what == 'scan':
            used = bytearray(0x10000)
            for result in pool.map(scan_one, jobs):
                for i, b in enumerate(result):
                    used[i] |= b
            at = 0
            while at < 0x10000:
                if used[at]:
                    at += 1
                    continue
                end = at
                while end < 0x10000 and not used[end]:
                    end += 1
                if end - at >= 16:
                    print(f'FF{at:04X}-FF{end - 1:04X}  {end - at:5} bytes')
                at = end
            return 0
        if not a.ranges or len(a.ranges) % 2:
            ap.error('check needs START END pairs')
        values = [int(x, 16) & 0xFFFF for x in a.ranges]
        ranges = tuple(zip(values[0::2], values[1::2]))
        import sections
        places = [(stage, section) for stage in sorted(sections.SECTIONS)
                  for section in (range(len(sections.SECTIONS[stage])) if a.sections else (0,))]
        jobs = [(stage, section, way, a.frames, ranges) for stage, section in places for way in WAYS]
        bad = 0
        for stage, section, players, problems in pool.map(check_one, jobs):
            for p in problems:
                bad += 1
                print(f'stage {stage} section {section}, {players} player{"s" if players > 1 else ""}: {p}')
        print(', '.join(f'FF{start:04X}-FF{end:04X}' for start, end in ranges) + ': ' +
              ('not safe to use' if bad else f'not read or written in {len(jobs)} runs of {a.frames} frames'))
        return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
