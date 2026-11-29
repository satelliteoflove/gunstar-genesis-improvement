#!/usr/bin/env python3
"""Check that two runs play the same game, frame of game by frame of game.

    tools/harness/same.py [--rom-a ROM] [--rom-b ROM] [--core-a NAME] [--core-b NAME]
                          [--stage N] [--section N] [--frames N] [--seed N] [--style NAME]
                          [--players 2] [--weapon NAME] [--state FILE] [--ignore FILE]
                          [--mortal] [--free] [--no-video] [--sound] [--verbose]
    tools/harness/same.py --rom-b ROM --movie scratch/fights/5-09-2p-flame+flame.json

This is the test an optimized ROM has to pass: given the same buttons for the same frame
of game, it must leave the same memory behind as the original. The two runs won't keep
the same time (that's the point of optimizing), so nothing is compared by video frame.
Instead:

  - both runs start from one saved state, made with the first ROM at a quiet moment early
    in the stage, so they agree on everything to begin with;
  - buttons are chosen from the number of frames the game has finished (FFA280), so both
    runs press the same things in the same frame of game however long each frame took;
  - memory is only looked at when the game has finished a frame and is waiting for the
    next (FFF704 is 1), and the two runs are compared where they have both been seen
    resting after the same frame.

Every byte of RAM is compared, apart from the ranges listed in
tools/harness/same_ignore.txt (or --ignore): sound driver state, the stack, the queue of
transfers to video memory, and so on, each with the reason. Differences are reported by
256-byte page with the first frame each appeared in, and the exit status is 1.

Video memory, the palette and the vertical scroll values are compared too, at the same
moments (--no-video leaves them out). They are what the queue of transfers produces, so
a change that queues fewer transfers still has to leave the same result there.

The players are given far more vitality than a run can use up, so that the run goes its
full length (--mortal leaves them as they are).

The game unpacks graphics and map data for what's coming in whatever time each frame
leaves over (the loader, 002506, run from the idle loop), so how many frames of game a
load takes depends on timing. Stage scripts and some objects wait for a load to end
before going on, so that feeds back into the game itself: a ROM that leaves more time
over gets its loads done in fewer frames, and what follows happens a frame or two sooner.
That is the same game arriving at a different moment, and this test can't tell it from a
real difference. So the test takes the loader's speed out of it. A load is stretches of
working something out (unpacking), each followed by a transfer to video memory that the
loader queues and then waits for the next frame of game to send (FFF754 is set while it
waits). Whenever the game comes to rest with a load going and the loader not waiting, the
test clears the "frame finished" flag, which makes the game treat the following vertical
blanks as late ones and start no new frame, until the loader has either finished or
queued its next transfer. Both runs are held the same way, so in both the loader gets as
much done between two frames of game as it possibly can, and a load takes the same
number of frames. The game's own code isn't touched, and nothing of what the loader
writes is excused.

One case gets past that. The test looks at the game once a video frame, a little before
the vertical blank. If a frame of game finishes its work after that look but before the
blank, the next frame of game starts at once, and the test never had the chance to hold
the game for the loader. That run's load is then a step behind the other's from there
on, and whatever waits on the load happens a frame later. It takes a frame's work ending
in that last sliver of a video frame while a load is going, which happened once in some
hundreds of runs (and happens to the original game merely slowed down just the same).
The test can't prevent it, so it notices it: a frame of game that was never seen at rest
while the loader had a job. The two runs are compared up to that frame and no further,
and the last line says "same game, as far as frame N". tools/harness/prove.py then plays
that run again with other buttons (--seed), which moves the timing.

--free turns that off and lets loads take the time they take. Then, while either run's
loader has a job, and for two frames each side, the loader's own memory and the tile
graphics in video memory are let differ; they have to agree again once it's done, and the
planes' tile tables are compared throughout. That is good for stretches where nothing
waits for a load (the first minute of every stage is such a stretch), and it checks the
game with the loader running as it really does.

Two things about screen effects are excused, because the game itself runs them by the
clock: the split screen on the airship's last stretch and its boss, and the frame in
which any effect's handler sets itself up (see SPLIT below, which says what is let
differ and why).

--sound compares sound as well: what the YM2612 and the PSG have been told (their
registers, from BlastEm's state) and the sound driver's own RAM. The driver runs once
every video frame, so its state only lines up between two runs while neither has had a
late frame; sound is compared from the start up to the first late frame in either run,
and the line it prints says how many frames that was. Use it on scenes that don't slow
down.

--state FILE starts both runs from a state saved earlier on BlastEm's core, instead of
playing the first ROM into --stage.

Both runs use BlastEm's core unless told otherwise. PicoDrive and BlastEm's interpreter
can't be used: their frames end just as the game starts a new one, so the game is never
seen at rest. The method itself is checked with `tools/build_rom.py --slow N`, which makes
the original game with a delay added to every frame: timing alone must not look like a
change in the game.
"""
import argparse
import contextlib
import io
import os
import random
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunstar import Gunstar, PLAYING
import bot

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FINISHED = 0xF704
PAGE = 256


def ignored(path):
    """Bytes allowed to differ: "START END reason" a line, hex, END inclusive."""
    reason = {}
    if os.path.exists(path):
        for line in open(path):
            fields = line.split('#')[0].split(None, 2)
            if len(fields) >= 2:
                for address in range(int(fields[0], 16) & 0xFFFF, (int(fields[1], 16) & 0xFFFF) + 1):
                    reason[address] = fields[2].strip() if len(fields) > 2 else ''
    return reason


LOADER_JOB = 0xF720
LOADER_WAITS = 0xF754   # set while the loader waits for a transfer it queued to be sent
DRIVER = (0xF800, 0xFB8F)   # the sound driver's own RAM
TILES = 0xC000          # video memory below this holds tile graphics; the planes' tables are above
# What the graphics loader works in: its unpacking buffer, its own variables, and a flag.
LOADER = ((0xB400, 0xB7FF), (0xF720, 0xF733), (0xF754, 0xF755))


def loader_owns(address):
    return any(lo <= address <= hi for lo, hi in LOADER)


# The split-screen effect (the vertical blank hook chosen by FFF74A = 8, at 001534, with
# the H-blank handler at 001704). On every video frame, late or not, the hook copies the
# values for the lower part of the screen from 9846-984D to 984E-9855, copies EC50 to
# EC00, and writes the first scroll values to the video chip; the handler then writes
# the lower part's during the frame. The copies and what's in the video chip at the end
# of a video frame therefore depend on whether a vertical blank fell during a frame's
# work. What they are copied from (9846-984D, EC50, E400) is compared as always. The
# hook installs itself over its first three video frames (the step at F74E, register
# copies at F7D0 and F7E4, the handler's code at EE00), which is excused for a few frames.
# Every such hook, the one that switches the effects off included (F74A = 0, at 001440),
# installs itself on the first vertical blank after it's chosen, late or not, and counts
# that in F74E. So when a frame of game that chooses a hook runs late in one run and not in
# the other, one has installed it by the end of that frame and the other hasn't yet. While
# the two runs' F74E differ, what an install writes (SPLIT_START, and the scroll values
# in SPLIT_VIDEO) is excused.
SPLIT_HOOK = 0xF74A
HOOK_STEP = 0xF74E
SPLIT = ((0x984E, 0x9855), (0xEC00, 0xEC01), (0xF750, 0xF751))
SPLIT_START = ((0xEE00, 0xEEFF), (0xF74E, 0xF74F), (0xF7D0, 0xF7D1), (0xF7E4, 0xF7E5))
SPLIT_VIDEO = ((0xF000, 0xF003), (0x10080, 0x10083))    # the scroll table's first entry; vertical scroll


def within(address, ranges):
    return any(lo <= address <= hi for lo, hi in ranges)


def starting_state(a, path):
    """Play the first ROM into the stage and save the machine at a quiet moment.

    Both runs start from this one state, so they agree on everything to begin with,
    the game's frame count included. The state is taken with the game at rest and the
    background loader idle, when the 68000 is in the idle loop at 000434, which no patch
    moves, and nothing on the stack points into code that a patch might have moved.
    """
    g = bot.begin(a.stage, a.core_a, a.players, bot.weapon_choice(a.weapon), rom=a.rom_a,
                  section=getattr(a, 'section', 0))
    for _ in range(600):
        g.both(1)
        if g.byte(FINISHED) == 1 and g.word(LOADER_JOB) == 0:
            break
    else:
        raise RuntimeError('the game never came to rest')
    if not getattr(a, 'mortal', False):                            # more vitality than a run can use up, so nobody dies
        for player in (bot.VITALITY, bot.VITALITY2):
            g.poke(player, 0x7F)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    g.save(path)
    g.close()


def run(rom, core, a, state):
    """Play on from the saved state. Returns {frame of game: (RAM, video)} for frames seen at rest."""
    g = Gunstar(rom=rom, core=bot.CORES[core])
    g.step(2)                                   # the core has to have run before it can load
    g.load(state)
    g.video = g.finished = 0
    start = g.done
    seen = {}
    free = getattr(a, 'free', False)
    held = False
    last_rest, job_before, out_of_step = None, 0, None
    for _ in range(a.frames):
        game_frame = (g.done - start) & 0xFFFF
        movie = getattr(a, 'buttons', None)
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
        if not free and g.byte(FINISHED) == 1:
            # A frame of game that was never seen at rest, with a load going: the loader
            # got no time after it, and this run's load is a step behind from here.
            frame = (g.done - start) & 0xFFFF
            if last_rest is not None and frame > last_rest + 1 and job_before and out_of_step is None:
                out_of_step = last_rest + 1
            last_rest = frame
        job_before = g.word(LOADER_JOB)
        if not free and g.word(LOADER_JOB) and not g.byte(LOADER_WAITS):
            # Hold the game where it is while the loader is working something out: with
            # the flag clear, the next vertical blank takes the frame for a late one and
            # doesn't start another, and the loader goes on working in the idle loop.
            if g.byte(FINISHED) == 1:
                g.poke(FINISHED, 0)
                held = True
            continue
        if held:
            g.poke(FINISHED, 1)
            held = False
        if g.byte(FINISHED) == 1:
            frame = (g.done - start) & 0xFFFF
            if frame not in seen:
                seen[frame] = (g.ram, None if a.no_video else zlib.compress(b''.join(g.vdp()), 1),
                               g.sound() if getattr(a, 'sound', False) and not g.late else None)
    late = g.late
    g.close()
    if getattr(a, 'out_of_step', None) is not None:
        a.out_of_step.append(out_of_step)
    return seen, late


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom-a')
    ap.add_argument('--rom-b')
    ap.add_argument('--core-a', default='blastem')
    ap.add_argument('--core-b')
    ap.add_argument('--stage', type=int, default=0)
    ap.add_argument('--section', type=int, default=0, help='a section of the stage (sections.py)')
    ap.add_argument('--frames', type=int, default=1800)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--style', default='mixed', choices=sorted(bot.STYLES))
    ap.add_argument('--players', type=int, default=1, choices=(1, 2))
    ap.add_argument('--weapon', default='force', help='force, lightning, chaser or flame; or a pair such as flame+chaser')
    ap.add_argument('--mortal', action='store_true', help='leave the players their ordinary vitality')
    ap.add_argument('--state', help='a BlastEm state to start both runs from')
    ap.add_argument('--movie', help="a pilot's movie (pilot.py --out): its buttons, from its state, to its end")
    ap.add_argument('--free', action='store_true', help="don't hold the game still during loads")
    ap.add_argument('--no-video', action='store_true')
    ap.add_argument('--sound', action='store_true', help="compare the sound chips and the driver's RAM too")
    ap.add_argument('--ignore', default=os.path.join(HERE, 'same_ignore.txt'))
    ap.add_argument('--verbose', action='store_true')
    a = ap.parse_args()
    core_b = a.core_b or 'blastem'
    if a.movie:
        import json
        movie = json.load(open(a.movie))
        a.buttons, a.players, a.state, a.frames = movie['buttons'], movie['players'], a.movie + '.state', 100000
    state = a.state or os.path.join(ROOT, 'scratch', 'same', f'start_{os.getpid()}.state')
    if not a.state:
        starting_state(a, state)
    a.out_of_step = []
    seen_a, late_a = run(a.rom_a, a.core_a, a, state)
    seen_b, late_b = run(a.rom_b, core_b, a, state)
    if not a.state:
        os.remove(state)
    out_of_step = min((frame for frame in a.out_of_step if frame is not None), default=None)

    def compare(stop):
        """Compare the frames both runs were seen at rest in, all of them or those before stop."""
        both = sorted(frame for frame in set(seen_a) & set(seen_b) if stop is None or frame < stop)
        skip = ignored(a.ignore)
        first, allowed, video = {}, {}, None
        # Frames in which either run's graphics loader is at work, and two frames each side.
        busy = [i for i, frame in enumerate(both)
                if any(seen[frame][0][LOADER_JOB:LOADER_JOB + 2] != b'\0\0' for seen in (seen_a, seen_b))]
        loading = {both[j] for i in busy for j in range(max(0, i - 2), min(len(both), i + 3))}
        # Frames with the split-screen effect on in either run, and the frames it starts in.
        on = [i for i, frame in enumerate(both)
              if any(seen[frame][0][SPLIT_HOOK:SPLIT_HOOK + 2] == b'\0\x08' for seen in (seen_a, seen_b))]
        split = {both[i] for i in on}
        starting = {both[j] for i in on if i == 0 or both[i - 1] not in split
                    for j in range(max(0, i - 1), min(len(both), i + 4))}
        sound, heard = None, 0
        for frame in both:
            (ram_a, video_a, sound_a), (ram_b, video_b, sound_b) = seen_a[frame], seen_b[frame]
            if sound_a is not None and sound_b is not None:
                # No late frame yet in either run, so the sound driver has run once a frame in both.
                heard += 1
                if sound is None and sound_a != sound_b:
                    sound = (frame, 'the sound chips: ' + ' '.join(
                        f'{i:03X}' for i in range(len(sound_a)) if sound_a[i] != sound_b[i]))
                if sound is None and ram_a[DRIVER[0]:DRIVER[1] + 1] != ram_b[DRIVER[0]:DRIVER[1] + 1]:
                    sound = (frame, "the driver's RAM: " + ' '.join(
                        f'{i:04X}' for i in range(DRIVER[0], DRIVER[1] + 1) if ram_a[i] != ram_b[i]))
            if video is None and video_a != video_b:
                va, vb = zlib.decompress(video_a), zlib.decompress(video_b)
                installing = ram_a[HOOK_STEP:HOOK_STEP + 2] != ram_b[HOOK_STEP:HOOK_STEP + 2]
                where = [i for i in range(TILES if frame in loading else 0, len(va)) if va[i] != vb[i]
                         and not ((frame in split or installing) and within(i, SPLIT_VIDEO))]
                if where:
                    video = (frame, where)
            if ram_a == ram_b:
                continue
            for page in range(0x10000 // PAGE):
                if ram_a[page * PAGE:(page + 1) * PAGE] == ram_b[page * PAGE:(page + 1) * PAGE]:
                    continue
                where = [page * PAGE + i for i in range(PAGE) if ram_a[page * PAGE + i] != ram_b[page * PAGE + i]]
                wrong = [w for w in where if w not in skip and not (frame in loading and loader_owns(w))
                         and not (frame in split and within(w, SPLIT))
                         and not (frame in starting and within(w, SPLIT + SPLIT_START))
                         and not (ram_a[HOOK_STEP:HOOK_STEP + 2] != ram_b[HOOK_STEP:HOOK_STEP + 2]
                                  and within(w, SPLIT_START))]
                if wrong:
                    first.setdefault(page, (frame, wrong))
                else:
                    allowed.setdefault(page, (frame, where))
        print(f'A: {len(seen_a)} frames seen at rest, {late_a} late.  B: {len(seen_b)} at rest, {late_b} late.  '
              f'Compared {len(both)} frames of game' + (f', {both[0]} to {both[-1]}' if both else '')
              + (f', the loader at work in {len(busy)}' if busy else '')
              + (f', the split-screen effect on in {len(split)}' if split else '') + '.')
        if a.verbose:
            for page, (frame, where) in sorted(allowed.items()):
                print(f'  allowed  FF{where[0]:04X} from frame {frame} '
                      f'({skip.get(where[0], "the loader at work, or the split-screen effect")})')
        for page, (frame, where) in sorted(first.items()):
            offsets = ' '.join(f'{w:04X}' for w in where[:12])
            print(f'  DIFFERS  FF{page * PAGE:04X} first at frame {frame}: {offsets}{" ..." if len(where) > 12 else ""}')
        if video:
            frame, where = video
            names = [f'video memory {w:04X}' if w < 0x10000 else f'palette {w - 0x10000:02X}' if w < 0x10080
                     else f'vertical scroll {w - 0x10080:02X}' for w in where[:8]]
            print(f'  DIFFERS  on the video chip first at frame {frame}: {", ".join(names)}'
                  f'{" ..." if len(where) > 8 else ""} ({len(where)} bytes)')
        wrong = dict(first)
        if video:
            wrong['video'] = video
        if getattr(a, 'sound', False):
            print(f'  sound compared in the first {heard} frames, up to the first late frame')
            if sound:
                wrong['sound'] = sound
                print(f'  DIFFERS  in sound first at frame {sound[0]}: {sound[1][:120]}')
            elif not heard:
                print('  no frames to compare sound in')
                wrong['sound'] = None
        if not both:
            print('nothing to compare')
            return 1
        if stop is not None:
            print(f'  a load fell out of step between the runs at frame {stop} of game (see the notes at the '
                  f'top of same.py); nothing after it was compared')
        print(('same game' + (f', as far as frame {stop}' if stop is not None else '')) if not wrong else f'{len(first)} pages of RAM differ that should not'
              + (', and the video chip differs' if video else '') + (', and the sound differs' if 'sound' in wrong else ''))
        return 1 if wrong else 0


    if out_of_step is None:
        return compare(None)
    # A load fell out of step in one run. If the runs agree all the same, that's that;
    # if not, only the frames before it can be compared.
    with contextlib.redirect_stdout(io.StringIO()) as whole:
        code = compare(None)
    if code == 0:
        print(whole.getvalue(), end='')
        return 0
    return compare(out_of_step)

if __name__ == '__main__':
    sys.exit(main())
