#!/usr/bin/env python3
"""Measure the work each frame of game takes, and compare two ROMs frame for frame.

    tools/harness/work.py [ROM [ROM2]] [--stage N] [--frames N] [--seed N] [--style NAME]
                          [--players 2] [--weapon NAME] [--out FILE]
    tools/harness/work.py [ROM [ROM2]] --movie scratch/fights/5-07-2p-flame+flame.json [--out FILE]

Each ROM is given the frame meter first (tools/build_rom.py --meter), which notes the
scanline each frame's work ended on and counts the vertical blanks that landed on
unfinished work. From those, the time from a frame's vertical blank to the end of its work
is known to within a scanline, on BlastEm, the reference emulator. With no ROM named it
measures the original.

Runs start from one saved state and take their buttons from the game's own frame count, as
in same.py, so frame 500 of one ROM is the same moment of the game as frame 500 of the
other, and their work can be set side by side. A frame's work is given as a share of a
video frame (262 lines); over 100% is a late frame. --out writes "frame work-in-lines" (and
the second ROM's) for every frame of game either ROM played, with - where one of them has
no figure: each ROM plays for the same length of real time, so the one with fewer late
frames gets further into the game.
"""
import argparse
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunstar import Gunstar, PLAYING
import bot
import same

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LINE, LATE = 0xFF30, 0xFF32
LINES, VBLANK = 262, 224


def metered(rom, tag):
    out = os.path.join(ROOT, 'build', f'work-{tag}.md')
    command = [os.path.join(ROOT, 'tools', 'build_rom.py'), '--meter', '-o', out]
    if rom:
        command += ['--from', rom]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    return out


def line_of(v):
    """The scanline for a value of the VDP's line counter, which skips back from EA to E5.

    E5 to EA come up twice (lines 229-234 and 235-240); the earlier is assumed.
    """
    return v if v <= 0xEA else v + 6


def run(rom, a, state):
    g = Gunstar(rom=rom, core=bot.CORES['blastem'])
    g.step(2)
    g.load(state)
    start, late_before = g.done, g.word(LATE)
    work, last = {}, 0
    movie, held = getattr(a, 'buttons', None), False
    for _ in range(a.frames):
        game_frame = (g.done - start) & 0xFFFF
        if movie:
            if game_frame >= len(movie) - 1:
                break
            buttons, buttons2 = movie[game_frame]
        else:
            rnd = random.Random(a.seed * 100003 + game_frame // 60)
            buttons = rnd.choice(bot.STYLES[a.style])
            buttons2 = rnd.choice(bot.STYLES[a.style]) if a.players == 2 else ''
        g.both(1, buttons, buttons2)
        if g.screen != PLAYING:
            break
        if movie:                                   # hold the game for the loader, as same.py does
            if g.word(same.LOADER_JOB) and not g.byte(same.LOADER_WAITS):
                if g.byte(same.FINISHED) == 1:
                    g.poke(same.FINISHED, 0)
                    held = True
                continue
            if held:
                g.poke(same.FINISHED, 1)
                held = False
        frame = (g.done - start) & 0xFFFF
        if g.byte(same.FINISHED) == 1 and frame != last:
            # The count of late vertical blanks belongs to this frame only if the frame
            # before it was seen at rest too; otherwise some of it is that frame's.
            late = (g.word(LATE) - late_before) & 0xFFFF
            if frame == last + 1:
                work[frame] = late * LINES + (line_of(g.byte(LINE)) - VBLANK) % LINES
            last, late_before = frame, g.word(LATE)
    g.close()
    return work


def describe(name, work):
    values = sorted(work.values())
    late = sum(v > LINES for v in values)
    pick = lambda share: values[min(len(values) - 1, int(len(values) * share))]
    print(f'{name}: {len(values)} frames, mean {100 * sum(values) / len(values) / LINES:.1f}%, '
          f'median {100 * pick(.5) / LINES:.0f}%, 90th {100 * pick(.9) / LINES:.0f}%, '
          f'99th {100 * pick(.99) / LINES:.0f}%, worst {100 * values[-1] / LINES:.0f}%; '
          f'late {late} ({100 * late / len(values):.1f}%)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom', nargs='?')
    ap.add_argument('rom2', nargs='?')
    ap.add_argument('--stage', type=int, default=0)
    ap.add_argument('--section', type=int, default=0, help='a section of the stage (sections.py)')
    ap.add_argument('--frames', type=int, default=3600)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--style', default='mixed', choices=sorted(bot.STYLES))
    ap.add_argument('--players', type=int, default=1, choices=(1, 2))
    ap.add_argument('--weapon', default='force', help='force, lightning, chaser or flame; or a pair such as flame+chaser')
    ap.add_argument('--out')
    ap.add_argument('--movie', help="a pilot's movie (pilot.py --out): its buttons, from its state, to its end")
    a = ap.parse_args()
    if a.movie:
        import json
        movie = json.load(open(a.movie))
        a.buttons, a.players, a.frames = movie['buttons'], movie['players'], 100000
    tag = f'{os.getpid()}'
    rom_a = metered(a.rom, tag + 'a')
    a.rom_a, a.core_a = rom_a, 'blastem'
    state = os.path.join(ROOT, 'scratch', 'same', f'work_{tag}.state')
    if a.movie:
        import shutil
        shutil.copy(a.movie + '.state', state)
    else:
        same.starting_state(a, state)
    work_a = run(rom_a, a, state)
    describe(os.path.basename(a.rom) if a.rom else 'original', work_a)
    work_b = None
    if a.rom2:
        rom_b = metered(a.rom2, tag + 'b')
        work_b = run(rom_b, a, state)
        describe(os.path.basename(a.rom2), work_b)
        both = sorted(set(work_a) & set(work_b))
        saved = [work_a[f] - work_b[f] for f in both]
        if saved:
            print(f'frame for frame over {len(both)} frames: the second ROM takes '
                  f'{100 * sum(saved) / len(saved) / LINES:.1f}% of a frame less on average '
                  f'({488 * sum(saved) / len(saved):.0f} cycles), from {100 * min(saved) / LINES:.1f}% '
                  f'to {100 * max(saved) / LINES:.1f}%')
        os.remove(rom_b)
    if a.out:
        with open(a.out, 'w') as f:
            for frame in sorted(set(work_a) | set(work_b or ())):
                f.write(f'{frame} {work_a.get(frame, "-")}' + (f' {work_b.get(frame, "-")}' if work_b else '') + '\n')
    os.remove(rom_a)
    os.remove(state)


if __name__ == '__main__':
    main()
