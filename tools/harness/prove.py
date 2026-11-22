#!/usr/bin/env python3
"""Run the same-game test (same.py) on a ROM in every section of every stage.

    tools/harness/prove.py ROM [--frames N] [--jobs N] [--stages 0,1,...] [--tag NAME]

Each of the sections that sections.py lists is played two ways for --frames frames
(3,600 unless given): two players with flame holding right and fire, and one player with
force moving about. That's 132 runs. Each starts from the state sections.py saved for that
section (it makes any that are missing), so the bosses and late stretches are covered and
not only the first minute of each stage. The players can't die, and nothing but their
shots hurries a fight along, so a run stays in its section's fight if that's where it starts.

Each run's output is kept in scratch/prove/TAG/. The summary lists every run that didn't
come out as the same game, and the exit status is 1 if any didn't.
"""
import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import sections

WAYS = (('2p', ['--players', '2', '--weapon', 'flame', '--style', 'right']),
        ('1p', ['--players', '1', '--weapon', 'force', '--style', 'mixed', '--seed', '3']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('--frames', type=int, default=3600)
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 4) - 2))
    ap.add_argument('--stages', help='stages to run, as 0,1,...; all unless given')
    ap.add_argument('--tag', help='the name of the folder for the output; the ROM\'s name unless given')
    a = ap.parse_args()
    rom = os.path.abspath(a.rom)
    out = os.path.join(ROOT, 'scratch', 'prove', a.tag or os.path.splitext(os.path.basename(rom))[0])
    os.makedirs(out, exist_ok=True)
    stages = [int(x) for x in a.stages.split(',')] if a.stages else sorted(sections.SECTIONS)
    runs = [(stage, section, name, options) for stage in stages
            for section in range(len(sections.SECTIONS[stage])) for name, options in WAYS]

    def one(run):
        stage, section, name, options = run
        log = os.path.join(out, f'{stage}-{section:02d}-{name}.log')
        with open(log, 'w') as f:
            code = subprocess.run([sys.executable, os.path.join(HERE, 'same.py'), '--rom-b', rom,
                                   '--stage', str(stage), '--section', str(section),
                                   '--frames', str(a.frames)] + options,
                                  stdout=f, stderr=subprocess.STDOUT).returncode
        lines = open(log).read().strip().splitlines()
        return run, code, lines

    bad = compared = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for (stage, section, name, _), code, lines in pool.map(one, runs):
            head = next((line for line in lines if line.startswith('A:')), '')
            if 'Compared ' in head:
                compared += int(head.split('Compared ')[1].split()[0])
            if code or not lines or lines[-1] != 'same game':
                bad += 1
                print(f'stage {stage} section {section} {name}: {lines[-1] if lines else "no output"}')
                for line in lines:
                    if 'DIFFERS' in line:
                        print('    ' + line.strip()[:150])
    print(f'{len(runs)} runs, {compared} frames of game compared: '
          + ('all the same game' if not bad else f'{bad} runs differ or failed'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
