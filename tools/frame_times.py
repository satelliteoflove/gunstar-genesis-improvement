#!/usr/bin/env python3
"""Measure how long every frame of game takes, original and patched, across the whole game.

    tools/frame_times.py [ROM] [--jobs N] [--players 2] [--weapon flame] [--style right] [--name NAME]

Runs tools/harness/work.py from the start of each of the 66 sections sections.py lists
(every stretch of every stage and every boss), a minute each, on the original and on ROM
(build/gunstar-patched.md unless given), with the same buttons for the same frame of game.
The time from a frame's vertical blank to the end of its work is known to within a
scanline, on BlastEm.

Each ROM plays for the same minute of real time, and every frame of game it plays in that
minute is counted. A ROM with fewer late frames gets further into the game in its minute,
so the patched ROM's count has more frames in it than the original's. (Until 2026-11-29
only the frames of game both ROMs reached were counted, which left out what the patched
game goes on to play: at the space shooter's boss that was a third of its minute, and the
heavier part of the fight.)

Writes docs/data/frame-times-NAME.json: for each of the two, how many frames took each
number of scanlines (262 is one video frame; more is a late frame), all sections together
and section by section. tools/readme_chart.py draws the README's chart from it. The
frame-by-frame figures are kept in scratch/frametimes/NAME/.
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'harness'))
import sections


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom', nargs='?', default=os.path.join(ROOT, 'build', 'gunstar-patched.md'))
    ap.add_argument('--jobs', type=int, default=12)
    ap.add_argument('--players', type=int, default=2)
    ap.add_argument('--weapon', default='flame')
    ap.add_argument('--style', default='right')
    ap.add_argument('--frames', type=int, default=3600)
    ap.add_argument('--name')
    a = ap.parse_args()
    name = a.name or f'{a.players}p-{a.weapon}'
    out = os.path.join(ROOT, 'scratch', 'frametimes', name)
    os.makedirs(out, exist_ok=True)
    places = [(stage, section) for stage in sorted(sections.SECTIONS) for section in range(len(sections.SECTIONS[stage]))]

    def one(place):
        stage, section = place
        path = os.path.join(out, f'{stage}-{section:02d}.txt')
        done = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'harness', 'work.py'),
                               os.path.join(ROOT, 'Gunstar Heroes (USA).md'), a.rom,
                               '--stage', str(stage), '--section', str(section), '--players', str(a.players),
                               '--weapon', a.weapon, '--style', a.style, '--frames', str(a.frames), '--out', path],
                              capture_output=True, text=True)
        return place, path, done

    total = [{}, {}]
    by_section = {}
    failed = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for (stage, section), path, done in pool.map(one, places):
            if done.returncode or not os.path.exists(path):
                failed += 1
                print(f'stage {stage} section {section}: failed: {done.stderr.strip().splitlines()[-1:]}')
                continue
            here = [{}, {}]
            for line in open(path):
                fields = line.split()
                for i, value in enumerate(fields[1:3]):
                    if value == '-':
                        continue
                    for counts in (total[i], here[i]):
                        counts[int(value)] = counts.get(int(value), 0) + 1
            by_section[f'{stage}-{section:02d}'] = {'original': here[0], 'patched': here[1]}
            n = [sum(h.values()) for h in here]
            late = [sum(c for v, c in h.items() if v > 262) for h in here]
            print(f'stage {stage} section {section}: {n[0]} frames, late {late[0]}; patched {n[1]}, late {late[1]}')
    data = {'what': f'{a.players} player{"s" if a.players > 1 else ""}, {a.weapon}, holding {a.style} and fire: a minute '
                    f'of real time from the start of each of {len(places)} sections, each ROM counted over all the '
                    f'frames of game it played; scanlines from vertical blank to the end of '
                    f"a frame's work (262 is one video frame), and how many frames took that long",
            'original': total[0], 'patched': total[1], 'sections': by_section}
    path = os.path.join(ROOT, 'docs', 'data', f'frame-times-{name}.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(data, open(path, 'w'), sort_keys=True)
    for i, which in enumerate(('original', 'patched')):
        n = sum(total[i].values())
        late = sum(c for v, c in total[i].items() if v > 262)
        print(f'{which}: {n} frames, {late} late ({100 * late / max(n, 1):.2f}%)')
    print(f'wrote {path}' + (f'; {failed} sections failed' if failed else ''))


if __name__ == '__main__':
    main()
