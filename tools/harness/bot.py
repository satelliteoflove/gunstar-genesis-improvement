#!/usr/bin/env python3
"""A crude player, for getting the game to do real work while something measures it.

    tools/harness/bot.py STAGE FRAMES [--seed N] [--style NAME] [--core blastem|trace]
                         [--prof FILE [--window A:B]] [--sheet FILE] [--mortal] [--log FILE]

It runs right, shoots, and jumps now and then, and its vitality is topped up every second
so it lives (--mortal leaves it alone). It prints the late frames in each second of play.
--prof needs the profiling core (tools/harness/build_trace_core.sh, and --core trace). It
writes "address executions cycles" for every 68000 instruction run, and FILE.calls with the
cycles spent inside each call (see calltree.py). Both are totals since power-on, so FILE0
and FILE.calls0 hold the totals as the stage began, for hot.py and calltree.py to take away.
--window A:B makes that the stretch from second A of play to second B. --log writes
"frame done screen" for every frame. --sheet writes a contact sheet, which shows the game
and so belongs in scratch/.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunstar import Gunstar, PLAYING

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORES = {'blastem': os.path.join(ROOT, 'build', 'cores', 'blastem', 'blastem_libretro.so'),
         'trace': os.path.join(ROOT, 'build', 'picodrive_trace_libretro.so'),
         'picodrive': os.path.join(ROOT, 'build', 'cores', 'picodrive', 'picodrive_libretro.so')}
VITALITY = 0xA424
STYLES = {
    'mixed': ['RIGHT+B', 'RIGHT+B', 'RIGHT+B', 'RIGHT+B+C', 'B', 'LEFT+B', 'RIGHT+DOWN+B', 'UP+B+C'],
    'right': ['RIGHT+B', 'RIGHT+B', 'RIGHT+B', 'RIGHT+B+C'],
    'stay': ['B', 'B', 'LEFT+B', 'RIGHT+B', 'UP+B', 'B+C'],
}


def play(stage, frames, seed=1, core='blastem', prof=None, sheet=None, mortal=False, log=None, quiet=False,
         style='mixed', window=None):
    g = Gunstar(core=CORES[core])
    g.start(stage)
    rnd = random.Random(seed)
    shots, per_second = [], []
    first, last = window or (0, frames // 60)
    out = open(log, 'w') if log else None
    for second in range(frames // 60):
        if prof and second == first:        # where the counts stood when the stretch began
            g._answer(f'prof {os.path.abspath(prof)}0')
            g._answer(f'calls {os.path.abspath(prof)}.calls0')
        if prof and second == last:
            g._answer(f'prof {os.path.abspath(prof)}')
            g._answer(f'calls {os.path.abspath(prof)}.calls')
            prof = None
        buttons = rnd.choice(STYLES[style])
        before = g.late
        for _ in range(60):
            g.step(1, buttons)
            if out:
                out.write(f'{g.video} {g.done} {g.screen:x}\n')
        per_second.append(g.late - before)
        if not mortal and g.screen == PLAYING:
            g.poke(VITALITY + 1, 100)
        if g.screen != PLAYING:
            g.press('START', 4, 26)             # get through whatever came up between stages
        if sheet and second % 10 == 0:
            path = f'{sheet}.{second:04d}.png'
            g.shot(path)
            shots.append((f'{second}s late {g.late} scr {g.screen:x}', path))
    if prof:
        g._answer(f'prof {os.path.abspath(prof)}')
        g._answer(f'calls {os.path.abspath(prof)}.calls')
    if sheet:
        from PIL import Image, ImageDraw
        pictures = [Image.open(p).convert('RGB').resize((320, 224)) for _, p in shots]
        page = Image.new('RGB', (320 * 5, 224 * ((len(pictures) + 4) // 5)))
        draw = ImageDraw.Draw(page)
        for i, (picture, (label, path)) in enumerate(zip(pictures, shots)):
            x, y = (i % 5) * 320, (i // 5) * 224
            page.paste(picture, (x, y))
            draw.rectangle((x, y, x + 150, y + 11), fill=(0, 0, 0))
            draw.text((x + 2, y), label, fill=(255, 255, 0))
            os.remove(path)
        page.save(sheet)
    total, late = g.video, g.late
    g.close()
    if not quiet:
        print(f'stage {stage}: {late} late of {total} frames ({100 * late / total:.1f}%)')
        print('late frames each second:', ' '.join(map(str, per_second)))
    return per_second


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stage', type=int)
    ap.add_argument('frames', type=int)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--core', default='blastem', choices=sorted(CORES))
    ap.add_argument('--prof')
    ap.add_argument('--sheet')
    ap.add_argument('--log')
    ap.add_argument('--mortal', action='store_true')
    ap.add_argument('--style', default='mixed', choices=sorted(STYLES))
    ap.add_argument('--window', help='A:B, the seconds of play --prof covers')
    a = ap.parse_args()
    window = tuple(map(int, a.window.split(':'))) if a.window else None
    play(a.stage, a.frames, a.seed, a.core, a.prof, a.sheet, a.mortal, a.log, style=a.style, window=window)


if __name__ == '__main__':
    main()
