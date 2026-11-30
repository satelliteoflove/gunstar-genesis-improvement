#!/usr/bin/env python3
"""Screenshots of the heaviest moment of a section, from the patched ROM.

    tools/harness/heavy_shots.py STAGE-SECTION... [--name 2p-flame] [--rom ROM] [--out scratch/rhdn]

tools/frame_times.py leaves the work of every frame of every section in
scratch/frametimes/NAME/. For each section named, this finds the second in which the
original game's frames took longest, plays the patched ROM to the middle of it with the
same buttons, and saves the picture at the game's own 320 by 224. The pictures are the
game's graphics, so they go in scratch/, which git ignores.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunstar import Gunstar, PLAYING
import bot
import same
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def heaviest(path, window=60):
    work = {}
    for line in open(path):
        fields = line.split()
        if fields[1] != '-':                       # a frame only the patched ROM reached
            work[int(fields[0])] = int(fields[1])
    frames = sorted(work)
    best, at = -1, frames[0]
    for i in range(0, len(frames) - window):
        total = sum(work[f] for f in frames[i:i + window])
        if total > best:
            best, at = total, frames[i + window // 2]
    return at, best / window / 262


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('places', nargs='+', help='STAGE-SECTION, such as 5-7; add @FRAME to choose the frame of game')
    ap.add_argument('--name', default='2p-flame')
    ap.add_argument('--rom', default=os.path.join(ROOT, 'build', 'gunstar-patched.md'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'scratch', 'rhdn'))
    a = ap.parse_args()
    players = int(a.name[0])
    weapon = a.name.split('-', 1)[1]
    for place in a.places:
        place, _, chosen = place.partition('@')
        stage, section = map(int, place.split('-'))
        if chosen:
            target, load = int(chosen), 0
        else:
            target, load = heaviest(os.path.join(ROOT, 'scratch', 'frametimes', a.name, f'{stage}-{section:02d}.txt'))
        run = argparse.Namespace(stage=stage, section=section, core_a='blastem', players=players, weapon=weapon,
                                 rom_a=None, mortal=False, frames=3600, seed=1, style='right')
        state = os.path.join(ROOT, 'scratch', 'same', f'shot_{os.getpid()}.state')
        same.starting_state(run, state)
        g = Gunstar(rom=a.rom, core=bot.CORES['blastem'])
        g.step(2)
        g.load(state)
        start = g.done
        for _ in range(8000):
            frame = (g.done - start) & 0xFFFF
            if frame >= target or g.screen != PLAYING:
                break
            if frame >= target - 4:
                # The runs keep the players alive with far more vitality than the game gives.
                # Show an ordinary amount in the picture.
                for record, value in ((bot.VITALITY, 96), (bot.VITALITY2, 84)):
                    g.poke(record, 0)
                    g.poke(record + 1, value)
            rnd = random.Random(run.seed * 100003 + frame // 60)
            buttons = rnd.choice(bot.STYLES[run.style])
            buttons2 = rnd.choice(bot.STYLES[run.style]) if players == 2 else ''
            g.both(1, buttons, buttons2)
        path = os.path.join(a.out, f'{stage}-{section:02d}-frame{target}.png')
        g.shot(path)
        g.close()
        os.remove(state)
        picture = Image.open(path)
        if picture.size == (640, 448):
            picture.resize((320, 224), Image.NEAREST).save(path)
        print(f'{path}: frame {target} of game' + (f", where the original's frames took {100 * load:.0f}% of a video frame" if load else ''))


if __name__ == '__main__':
    main()
