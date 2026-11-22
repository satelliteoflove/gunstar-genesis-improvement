#!/usr/bin/env python3
"""A crude player, for getting the game to do real work while something measures it.

    tools/harness/bot.py STAGE FRAMES [--seed N] [--style NAME] [--core blastem|trace]
                         [--players 2] [--weapon NAME] [--weapon2 NAME] [--section N] [--hurry S]
                         [--prof FILE [--window A:B]] [--sheet FILE] [--mortal] [--log FILE]

It runs right, shoots, and jumps now and then, and its vitality is topped up every second
so it lives (--mortal leaves it alone). --style picks the mix of moves. With --players 2 a
second bot plays on pad 2. --weapon is force, lightning, chaser or flame, or two joined by + (flame+chaser) to give
both players that pair once play starts (--weapon2 is player 2's choice on the weapon screen). It prints the late frames in each second of play.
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
         'picodrive': os.path.join(ROOT, 'build', 'cores', 'picodrive', 'picodrive_libretro.so'),
         # BlastEm's interpreter (build_coverage_core.sh): the same machine with slightly different timing
         'cov': os.path.join(ROOT, 'build', 'blastem-cov', 'libblastem.so')}
VITALITY, VITALITY2 = 0xA424, 0xA624
WEAPONS = ['force', 'lightning', 'chaser', 'flame']
STYLES = {
    'mixed': ['RIGHT+B', 'RIGHT+B', 'RIGHT+B', 'RIGHT+B+C', 'B', 'LEFT+B', 'RIGHT+DOWN+B', 'UP+B+C'],
    'right': ['RIGHT+B', 'RIGHT+B', 'RIGHT+B', 'RIGHT+B+C'],
    'stay': ['B', 'B', 'LEFT+B', 'RIGHT+B', 'UP+B', 'B+C'],
    'walk': [],                                 # chosen frame by frame; see walk()
}


def walk(frame):
    """Right and fire, letting go of fire now and then, with a jump every 24 frames."""
    return 'RIGHT' + ('+B' if frame % 32 < 28 else '') + ('+C' if frame % 24 < 8 else '')


def hurry(g):
    """Cut by a third the vitality of every object that has 100 or more, players aside."""
    for record in [0xA800] + list(range(0xC800, 0xE000, 0x60)):
        vitality = g.word(record + 0x24)
        if g.word(record) and 100 <= vitality < 0x8000:
            vitality = vitality * 2 // 3
            g.poke(record + 0x24, vitality >> 8)
            g.poke(record + 0x25, vitality)


def weapon_pair(text):
    """'flame' or 'flame+chaser' as (index of the weapon to choose on the weapon screen, or the pair)."""
    names = text.split('+')
    if not 1 <= len(names) <= 2 or any(n not in WEAPONS for n in names):
        raise SystemExit(f'weapon must be one of {WEAPONS}, or two joined by +, not {text!r}')
    return tuple(WEAPONS.index(n) for n in names)


def weapon_choice(text):
    """What begin() takes for a weapon: an index for one name, a pair for two joined by +."""
    pair = weapon_pair(text)
    return pair if len(pair) == 2 else pair[0]


def begin(stage, core='blastem', players=1, weapon=0, weapon2=None, rom=None, section=0):
    """weapon is an index, or a pair (first, second) that both players are given once play starts.
    section is one of the stage's sections (sections.py)."""
    pair = weapon if isinstance(weapon, tuple) and len(weapon) == 2 else None
    if isinstance(weapon, tuple):
        weapon = weapon[0]
    g = Gunstar(rom=rom, core=CORES[core])
    if pair and section:
        # Getting to a section means playing to it, and the bots can't reach every section
        # with every weapon. The slots are written below whatever was chosen, so start from
        # a saved state if one of the pair's weapons has one, or else flame's.
        import sections
        for choice in (pair[0], pair[1], WEAPONS.index('flame')):
            if os.path.exists(sections.state_path(g.core_name, stage, section, players, choice, weapon2, False)):
                weapon = choice
                break
    g.start(stage, weapon=weapon, players=players, weapon2=weapon2, section=section)
    if pair:
        # The slots hold 4 force, 8 lightning, 12 chaser, 16 flame; byte 72 = 3 uses both slots.
        for record in (0xA400, 0xA600)[:players]:
            for address, value in ((0x6E, 4 * pair[0] + 4), (0x70, 4 * pair[1] + 4)):
                g.poke(record + address, 0)
                g.poke(record + address + 1, value)
            g.poke(record + 0x72, 3)
            g.poke(record + 0x81, g.byte(record + 0x81) | 1)    # redraw the weapon icons
    g.players = players
    return g


def second_of_play(g, rnd, style, mortal=False, each_frame=None):
    """Hold one choice of buttons on each pad for a second, then top up vitality."""
    if style != 'walk':
        buttons = rnd.choice(STYLES[style])
        buttons2 = rnd.choice(STYLES[style]) if g.players == 2 else ''
    for _ in range(60):
        if style == 'walk':
            buttons = walk(g.video)
            buttons2 = walk(g.video + 12) if g.players == 2 else ''
        g.both(1, buttons, buttons2)
        if each_frame:
            each_frame()
    if g.screen == PLAYING:
        if not mortal:
            g.poke(VITALITY + 1, 100)
            if g.players == 2:
                g.poke(VITALITY2 + 1, 100)
    else:
        g.press('START', 4, 26)                 # get through whatever came up between stages


def play(stage, frames, seed=1, core='blastem', prof=None, sheet=None, mortal=False, log=None, quiet=False,
         style='mixed', window=None, players=1, weapon=0, weapon2=None, section=0, hurry_every=0, rom=None):
    g = begin(stage, core, players, weapon, weapon2, rom=rom, section=section)
    rnd = random.Random(seed)
    shots, per_second = [], []
    out = open(log, 'w') if log else None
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
        if hurry_every and second and second % hurry_every == 0 and g.screen == PLAYING:
            hurry(g)
        before = g.late
        second_of_play(g, rnd, style, mortal,
                       (lambda: out.write(f'{g.video} {g.done} {g.screen:x}\n')) if out else None)
        per_second.append(g.late - before)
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
    ap.add_argument('--players', type=int, default=1, choices=(1, 2))
    ap.add_argument('--weapon', default='force', help='force, lightning, chaser or flame; or a pair such as flame+chaser')
    ap.add_argument('--weapon2', choices=WEAPONS)
    ap.add_argument('--section', type=int, default=0)
    ap.add_argument('--rom', help='a ROM other than the original, such as build/gunstar-patched.md')
    ap.add_argument('--hurry', type=int, default=0, help='S: cut vitality by a third every S seconds')
    a = ap.parse_args()
    window = tuple(map(int, a.window.split(':'))) if a.window else None
    play(a.stage, a.frames, a.seed, a.core, a.prof, a.sheet, a.mortal, a.log, style=a.style, window=window,
         players=a.players, weapon=weapon_pair(a.weapon) if '+' in a.weapon else WEAPONS.index(a.weapon),
         weapon2=WEAPONS.index(a.weapon2) if a.weapon2 else None, section=a.section, hurry_every=a.hurry,
         rom=os.path.abspath(a.rom) if a.rom else None)


if __name__ == '__main__':
    main()
