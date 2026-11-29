#!/usr/bin/env python3
"""Check that a changed ROM tells the sound chips the same things as the original.

    tools/harness/soundtest.py ROM [--against ROM] [--medleys N] [--only HEX,...] [--all]

Each ROM is played from switching on to the stage select screen with the same buttons,
and saved there with the sound stopped. That screen never slows down, so the sound
driver runs exactly once a frame in both. Each ROM starts from its own state, not one
shared state, because the Z80's sample player is loaded once, when the machine is
switched on, and a state saved from the original would bring the original's along.
Then, for each ROM:

  - every sound the driver knows is requested by itself (its number written into the
    driver's queue at FFF80A): the 27 songs for 1,200 frames each, and the 86 sound
    effects and samples for 240 frames each;
  - N "medleys" (16 unless given) are played: a song with sound effects requested over it
    every few frames for half a minute, chosen at random but the same for both ROMs, and
    often the same effect again and again, as a weapon does in play.

After every frame the two are compared: what the YM2612 and PSG have been told (their
registers, each channel's frequency and key state, from BlastEm's state; see Game.sound in
play.py) and the driver's own RAM. Writes that change nothing can vanish without showing,
which is the point; anything that leaves a chip in a different state shows.

One kind of difference is reported apart and doesn't fail the test: a register that is 0
in one ROM and not the other. That is the game's own sample-end bug (see one() below and
docs/bugs.md), which strikes or not depending on timing to the cycle. How long each one
lasted is printed, because a ROM that writes the chip less often also repairs such a
register less often. patch/sample_end.s fixes that bug, so a ROM with it should never be
the one struck; --fixed makes it a failure if it is.

--against compares with another ROM instead of the original.
"""
import argparse
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunstar import Gunstar, TITLE, WEAPONS, STAGES
import bot

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATES = os.path.join(ROOT, 'scratch', 'same')
QUEUE = 0xF80A
DRIVER = (0xF800, 0xFB8F)
SONGS = range(0x81, 0x9C)
# F3 is left out: nothing is behind that number, and the Z80 goes off reading the video chip
# for a sample, which stops BlastEm and would hang a real console.
EFFECTS = [number for number in range(0xA0, 0xF6) if number != 0xF3]
STOP = 0xF9


def make_state(rom, path, like=None):
    """A ROM played from power-on to the stage select screen, with the sound stopped.

    Returns the path and the driver's memory as it was when the song was stopped. What a
    stopped song leaves in the chips (each channel's side, the PSG's tones) depends on where
    in the song it was stopped, and a ROM whose loads on the way here took a frame or two
    less is that much further along in it at any given frame. So the second ROM is given
    the first's memory as `like`, and its song is stopped at the frame where the driver's
    memory is the same, which is the same place in the song.
    """
    g = Gunstar(rom=rom, core=bot.CORES['blastem'])
    g.step(700)
    while g.screen != TITLE:
        g.press('START', 4, 56)
    g.step(120)
    g.press('START', 4, 40)
    while g.screen != WEAPONS:
        g.press('START', 4, 26)
    g.step(150)
    for _ in range(40):
        if g.screen != WEAPONS:
            break
        g.press('C', 4, 36)
    g.until(lambda g: g.screen == STAGES, limit=600)
    span = DRIVER[1] - DRIVER[0] + 1
    if like is None:
        g.step(200)
    else:
        g.step(170)
        for _ in range(60):
            if g.bytes(DRIVER[0], span) == like:
                break
            g.step(1)
        else:
            print(f"{os.path.basename(rom)}: its song never came to where the other ROM's was stopped; "
                  'the two start from different places in it')
    memory = g.bytes(DRIVER[0], span)
    g.poke(QUEUE, STOP)
    g.step(60)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    g.save(path)
    g.close()
    return path, memory


def play(rom, state, script, frames):
    """Run frames from the state, making the requests in script ({frame: sound}).

    Returns, for each frame: what the chips have been told, the driver's RAM, and
    register 2B (whether the sample channel is on).
    """
    g = Gunstar(rom=rom, core=bot.CORES['blastem'])
    g.step(2)
    g.load(state)
    g.video = g.finished = 0
    heard = []
    for frame in range(frames):
        if frame in script:
            g.poke(QUEUE, script[frame])
        g.step(1)
        heard.append((g.sound(), g.ram[DRIVER[0]:DRIVER[1] + 1], g.section(4)[0x2B - 0x21]))
    late, screen = g.late, g.screen
    g.close()
    return heard, late, screen


REGISTERS = 287         # the first bytes of Game.sound() are the YM2612's registers
LATCHES = 317           # then each channel's latched frequency; the PSG after that


def place(i):
    """Where byte i of Game.sound() comes from."""
    if i < 151:
        return f'register {0x21 + i:02X}'
    if i < REGISTERS:
        return f'register {0x30 + i - 151:02X} (second half)'
    if i < REGISTERS + 24:
        return f'channel {(i - REGISTERS) // 4 + 1} latch'
    return 'channel 3 special' if i < LATCHES else 'PSG'


def one(job):
    """Play one script on both ROMs. Returns (name, differences, strays).

    A stray is the game's own sample-end bug at work (docs/bugs.md): one run has 0 in a
    register where the other has something else. When a sample ends, the Z80 turns the
    sample channel off without the guard it uses everywhere else, and if the 68000 takes
    the chip at that moment the 0 lands in the register the 68000 wrote last. Whether that
    happens depends on timing to the cycle, so two ROMs can't be expected to agree on it.
    It also leaves the sample channel switched on in that run, which is checked. Strays
    are counted apart, with how many frames each lasted. Everything else is a difference.
    """
    name, (against, state_a), (rom, state_b), script, frames = job
    try:
        a, late_a, screen_a = play(against, state_a, script, frames)
        b, late_b, screen_b = play(rom, state_b, script, frames)
    except RuntimeError as error:
        return name, [f'could not be played: {error}'], []
    if late_a or late_b or screen_a != STAGES or screen_b != STAGES:
        return name, [f'the screen did not stay put ({late_a} and {late_b} late frames)'], []
    differences, strays, open_strays = [], [], {}
    for frame, ((chips_a, ram_a, dac_a), (chips_b, ram_b, dac_b)) in enumerate(zip(a, b)):
        if ram_a != ram_b:
            where = ' '.join(f'{DRIVER[0] + i:04X}' for i in range(len(ram_a)) if ram_a[i] != ram_b[i])
            differences.append(f"the driver's RAM differs at frame {frame}: {where[:80]}")
            break
        where = [i for i in range(len(chips_a)) if chips_a[i] != chips_b[i]]
        registers = [i for i in where if i < REGISTERS]
        # A stray leaves the sample channel on (2B still 80) in the run it struck, since
        # the 0 that should have turned it off went elsewhere.
        zeroed = [i for i in registers if i in open_strays
                  or (chips_a[i] == 0 and dac_a == 0x80) or (chips_b[i] == 0 and dac_b == 0x80)]
        for i in list(open_strays):
            if i not in zeroed:
                side, began = open_strays.pop(i)
                strays.append(f'{place(i)} was 0 in {side} for {frame - began} frames from frame {began}')
        for i in zeroed:
            open_strays.setdefault(i, ('the first ROM' if chips_a[i] == 0 else 'the second ROM', frame))
        # A channel's latch follows its registers, so it may differ while a stray is open.
        unexplained = [i for i in where if i not in zeroed and not (zeroed and REGISTERS <= i < LATCHES)]
        if unexplained and len(differences) < (10 if ALL else 1):
            differences.append(f'the chips differ at frame {frame}: ' + ', '.join(
                f'{place(i)} {chips_a[i]:02X}/{chips_b[i]:02X}' for i in unexplained)[:100])
    for i, (side, began) in open_strays.items():
        strays.append(f'{place(i)} was 0 in {side} from frame {began} to the end ({len(a) - began} frames)')
    return name, differences, strays


ALL = False


def _all(value):
    global ALL
    ALL = value


def medley(seed):
    rnd = random.Random(seed)
    script = {0: rnd.choice(list(SONGS))}
    favorite = rnd.choice(list(EFFECTS))
    frame = 20
    while frame < 1800:
        if rnd.random() < 0.03:
            favorite = rnd.choice(list(EFFECTS))
        if rnd.random() < 0.02:
            script[frame] = rnd.choice(list(SONGS))
        else:
            script[frame] = favorite if rnd.random() < 0.7 else rnd.choice(list(EFFECTS))
        frame += rnd.choice((2, 3, 4, 5, 6, 8, 12, 20, 40))
    return script


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('--against', help='the ROM to compare with, if not the original')
    ap.add_argument('--medleys', type=int, default=16)
    ap.add_argument('--only', help='sound numbers in hex, to test just those')
    ap.add_argument('--all', action='store_true', help='list up to ten differences a test, not the first')
    ap.add_argument('--fixed', action='store_true',
                    help="the ROM has the sample-end bug fixed: fail if the bug strikes it")
    a = ap.parse_args()
    rom = os.path.abspath(a.rom)
    against = os.path.abspath(a.against) if a.against else None
    state, memory = make_state(against, os.path.join(STATES, f'soundtest_{os.getpid()}_a.state'))
    first = (against, state)
    second = (rom, make_state(rom, os.path.join(STATES, f'soundtest_{os.getpid()}_b.state'), memory)[0])
    jobs = []
    only = [int(x, 16) for x in a.only.split(',')] if a.only else None
    for number in list(SONGS) + list(EFFECTS):
        if only is None or number in only:
            jobs.append((f'sound {number:02X}', first, second, {0: number}, 1200 if number in SONGS else 240))
    if only is None:
        for seed in range(a.medleys):
            jobs.append((f'medley {seed}', first, second, medley(seed), 1800))
    bad = stray = struck = 0
    with ProcessPoolExecutor(max_workers=min(14, os.cpu_count() or 4), initializer=_all,
                             initargs=(a.all,)) as pool:
        for name, differences, strays in pool.map(one, jobs):
            bad += bool(differences)
            stray += len(strays)
            for line in differences:
                print(f'{name}: {line}')
            for line in strays:
                print(f'{name}: sample-end bug: {line}')
                struck += 'the second ROM' in line
    os.remove(first[1])
    os.remove(second[1])
    minutes = sum(job[4] for job in jobs) / 3600
    print(f'{len(jobs)} tests, {minutes:.0f} minutes of sound on each ROM: '
          + ('all the same' if not bad else f'{bad} differ')
          + (f", apart from {stray} times the game's sample-end bug struck one ROM and not the other"
             f' ({stray - struck} the first, {struck} the second)' if stray else ''))
    if a.fixed and struck:
        print('the bug struck the ROM that should have it fixed')
    return 1 if bad or (a.fixed and struck) else 0


if __name__ == '__main__':
    sys.exit(main())
