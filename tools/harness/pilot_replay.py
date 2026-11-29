#!/usr/bin/env python3
"""pilot_replay.py MOVIE [ROM ...] [--sheet]: play a pilot's movie on the original and on each ROM named, and compare.

Each ROM starts from the movie's saved state and is given the movie's buttons for each frame of game, with the game
held for the loader as same.py does. Reports whether each ROM played the same game as the original (the players'
and the objects' memory, frame of game by frame of game), how the fight went, and how many video frames ran late.
"""
import argparse, json, os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot, same
from gunstar import PLAYING
import pilot

def play(rom, movie, state, players, shots=None, tail=0):
    f = pilot.Fight(rom, state, players)
    g = f.g
    buttons = movie['buttons']
    seen = {}; track = []; late = held = video = 0
    last = -1
    while g.screen == PLAYING and f.frame() < len(buttons) - 1 + tail:
        n = f.frame()
        b = buttons[min(n, len(buttons) - 1)]
        before = g.done
        was_held = f.advance(b[0], b[1])
        video += 1
        if was_held: held += 1
        elif g.done == before: late += 1
        n = f.frame()
        if n != last and g.byte(same.FINISHED) == 1 and not was_held:
            ram = g.ram
            seen[n] = zlib.crc32(ram[0xA400:0xA800] + ram[0xB800:0xE000])
            now = pilot.look(ram)
            track.append((n, video, now['boss'], now['vit1'], now['vit2']))
            if shots and n % shots[1] == 0:
                g.shot(os.path.join(shots[0], f'{n:05d}.png'))
        last = n
    g.close()
    return dict(seen=seen, track=track, late=late, held=held, video=video, frames=f.frame())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('movie'); ap.add_argument('roms', nargs='*')
    ap.add_argument('--sheet', action='store_true', help='save a sheet of pictures of the original, one every two seconds of game')
    a = ap.parse_args()
    movie = json.load(open(a.movie)); state = a.movie + '.state'
    shots = None
    if a.sheet:
        folder = a.movie + '.shots'; os.makedirs(folder, exist_ok=True); shots = (folder, 120)
    base = play(None, movie, state, movie['players'], shots)
    def report(name, r):
        t = r['track']
        alive = next((i for i, x in enumerate(t) if x[2] is not None and x[2] > 0), None)
        won = None if alive is None else next((x for x in t[alive:] if x[2] is None or x[2] <= 0), None)
        print(f'{name}: {r["frames"]} frames of game in {r["video"]} video frames; late {r["late"]} '
              f'({100 * r["late"] / max(1, r["video"] - r["held"]):.1f}% of those not held for a load), held for loads {r["held"]}; '
              + (f'boss beaten at frame {won[0]} of game ({won[1] / 59.92:.1f} s of real time), ' if won else 'boss not beaten, ')
              + f'player 1 ends with vitality {t[-1][3]}')
    report('original', base)
    for rom in a.roms:
        r = play(rom, movie, state, movie['players'])
        report(os.path.basename(rom), r)
        both = sorted(set(base['seen']) & set(r['seen']))
        bad = [n for n in both if base['seen'][n] != r['seen'][n]]
        print(f'  compared {len(both)} frames of game with the original: ' + ('the same game' if not bad else f'{len(bad)} differ, the first at frame {bad[0]}'))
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
