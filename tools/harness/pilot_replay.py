#!/usr/bin/env python3
"""pilot_replay.py MOVIE [ROM ...] [--sheet]: play a pilot's movie on the original and on each ROM named, and compare.

Each ROM starts from the movie's saved state and is given the movie's buttons for each frame of game, with the game
held for the loader as same.py does. Reports whether each ROM played the same game as the original (the players'
and the objects' memory, frame of game by frame of game), how the fight went, and how many video frames ran late.
"""
import argparse, json, os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import same
from gunstar import PLAYING
import pilot

FPS = 59.9227


def play(rom, movie, state, players, shots=None, prof=None, window=None):
    """Play the movie. seen: a checksum of the game's memory for each frame of game seen at rest. late_at: the
    frames of game during which a video frame ran late (one entry for each late video frame). loading: the video
    frames in which no frame of game was counted while the loader had a job, which is the game waiting for
    graphics and not slowdown; they aren't in late_at."""
    f = pilot.Fight(rom, state, players, movie.get('core', 'blastem'), movie.get('hold', True))
    g = f.g
    first, last_second = window or (0, 1 << 30)
    marks = {}                                     # video frames gone by at each five seconds of game
    writing = None
    buttons = movie['buttons']
    seen = {}; late_at = []; held = video = loading = 0
    last = -1
    vitality = None
    decided = 0
    while g.screen == PLAYING and f.frame() < len(buttons) - 1:
        if not f.hold and f.frame() >= decided:
            # On the profiling core, saving the machine's state shifts its timing a little, and the pilot
            # saved it at each decision. Save it at the same moments here so the game goes the same way.
            g.save(f.handover)
            decided += pilot.DECIDE
        if prof and f.frame() >= first * 60:        # where the counts stood when the stretch began
            g._answer(f'prof {os.path.abspath(prof)}0')
            g._answer(f'calls {os.path.abspath(prof)}.calls0')
            writing, prof = prof, None
        if f.frame() >= last_second * 60:
            break
        marks.setdefault(f.frame() // 300, video)
        b = buttons[f.frame()]
        before = g.done
        was_held = f.advance(b[0], b[1])
        video += 1
        if was_held: held += 1
        elif g.done == before:
            if g.word(same.LOADER_JOB): loading += 1
            else: late_at.append(f.frame())
        n = f.frame()
        if n != last and (g.byte(same.FINISHED) == 1 or not f.hold) and not was_held:
            ram = g.ram
            seen[n] = zlib.crc32(ram[0xA400:0xA800] + ram[0xB800:0xE000])
            vitality = pilot.look(ram)['vit'][:players]
            if shots and n % shots[1] == 0:
                g.shot(os.path.join(shots[0], f'{n:05d}.png'))
        last = n
    if writing:
        g._answer(f'prof {os.path.abspath(writing)}')
        g._answer(f'calls {os.path.abspath(writing)}.calls')
    if not f.hold:
        os.remove(f.handover)
    f.close()
    marks[f.frame() // 300 + 1] = video
    return dict(marks=marks, seen=seen, late_at=late_at, late=len(late_at), held=held + loading, video=video, frames=f.frame(), vitality=vitality)


def compare(base, other):
    """How many frames of game both runs showed at rest, and the first that differs (None if none does)."""
    both = sorted(set(base['seen']) & set(other['seen']))
    bad = [n for n in both if base['seen'][n] != other['seen'][n]]
    return len(both), (bad[0] if bad else None)


def share(r): return 100 * r['late'] / max(1, r['video'] - r['held'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('movie'); ap.add_argument('roms', nargs='*')
    ap.add_argument('--sheet', action='store_true', help='save a sheet of pictures of the original, one every two seconds of game')
    ap.add_argument('--window', help='A:B, the seconds of game --prof covers')
    ap.add_argument('--prof', help="profile the fight; the movie must have been made with pilot.py --core trace, "
                                   "and it is played on the ROM it was made with")
    a = ap.parse_args()
    movie = json.load(open(a.movie)); state = a.movie + '.state'
    shots = None
    if a.sheet:
        folder = a.movie + '.shots'; os.makedirs(folder, exist_ok=True); shots = (folder, 120)
    if not movie.get('hold', True):
        r = play(movie['rom'], movie, state, movie['players'], shots, a.prof,
                 tuple(map(int, a.window.split(':'))) if a.window else None)
        keys = sorted(r['marks'])
        print('late video frames in each five seconds of game: ' + ' '.join(
            str(r['marks'][b] - r['marks'][a_] - 300 * (b - a_)) for a_, b in zip(keys, keys[1:-1])))
        print(f'{os.path.basename(movie["rom"] or "original")}: {r["frames"]} frames of game in {r["video"]} video frames; '
              f'late {r["video"] - r["frames"]}; vitality at the end {r["vitality"]} (the pilot\'s game ended with {movie["vitality"][1]})')
        return
    base = play(None, movie, state, movie['players'], shots)
    print(f'the fight: {movie.get("outcome", "")}')
    def report(name, r):
        print(f'{name}: {r["frames"]} frames of game in {r["video"]} video frames ({r["video"] / FPS:.1f} s); late {r["late"]} '
              f'({share(r):.1f}% of those not spent on a load), on loads {r["held"]}; vitality at the end {r["vitality"]}')
    report('original', base)
    for rom in a.roms:
        r = play(rom, movie, state, movie['players'])
        report(os.path.basename(rom), r)
        n, bad = compare(base, r)
        print(f'  compared {n} frames of game with the original: ' + ('the same game' if bad is None else f'they differ from frame {bad}'))
    if a.sheet:
        from PIL import Image, ImageDraw
        files = sorted(os.listdir(shots[0])); cols = 5
        sheet = Image.new('RGB', (cols * 320, ((len(files) + cols - 1) // cols) * 236), (30, 30, 30)); d = ImageDraw.Draw(sheet)
        for i, name in enumerate(files):
            im = Image.open(os.path.join(shots[0], name)).resize((320, 224), Image.NEAREST)
            x, y = (i % cols) * 320, (i // cols) * 236
            sheet.paste(im, (x, y + 12)); d.text((x + 4, y), f'{int(name[:5]) / 60:.0f} s of game', fill=(255, 255, 0))
            os.remove(os.path.join(shots[0], name))
        os.rmdir(shots[0]); sheet.save(a.movie + '.png'); print('pictures:', a.movie + '.png')


if __name__ == '__main__':
    main()
