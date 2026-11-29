#!/usr/bin/env python3
"""The showcase reel: a title card, some of the heaviest fights on the original and on the
patched ROM side by side, and an end card.

    tools/harness/reel.py                    # scratch/video/gunstar-reel.mp4
    tools/harness/reel.py --cards            # only the two cards, as PNGs, to look at
    tools/harness/reel.py --still 3:10       # one picture: scene 3, ten seconds in
    tools/harness/reel.py --again            # record the fights afresh (they are kept otherwise)

The fights are the pilot's movies that fights.py keeps in scratch/fights/: two players,
each with two flame weapons, played by a script that aims and dodges, with no cheats. A
movie holds the buttons for each frame of game, so both ROMs play the same fight.

Each scene is a stretch of one fight. Both sides start it at the same frame of game and
run for the same length of real time, so where the original runs late it falls behind and
the patched game gets further. Unless SCENES names a start, the stretch is the one where
the original has the most late frames. Late frames while the game is loading aren't
counted for that, and a stretch with one of the game's own long frames in it (a scene
change, which no patch alters) is passed over. The fight is played twice on each ROM: once
with no pictures to find the stretch, and once to take its pictures.

Under each picture: the frames of game finished in the last second, the speed and the late
frames in the scene so far, how much of the game has been played, and the last ten
seconds' speed as a chart. The sound is the patched game's.

Everything it writes shows the game, so it goes in scratch/, which git ignores. Needs
ffmpeg and numpy.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunstar import Gunstar, PLAYING
import bot
import same
import video

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIGHTS = os.path.join(ROOT, 'scratch', 'fights')
OUT = os.path.join(ROOT, 'scratch', 'video')
WORK = os.path.join(OUT, 'reel-work')
PATCHED = os.path.join(ROOT, 'build', 'gunstar-patched.md')

# The fight (stage-section, as sections.py numbers them), what the header calls it, how
# many seconds to show, and where to start in seconds of the original's run (None: the
# heaviest stretch).
SCENES = [
    ('1-06', "Stage 2's boss, Seven Force", 20, None),
    ('2-01', 'Stage 3, the fight at the top of the climb', 15, None),
    ('2-07', "Stage 3's boss, the helicopter", 25, None),
    ('5-07', "The space shooter's boss", 30, None),
    ('5-09', 'The boss rush', 25, None),
    ('6-07', 'The last boss', 20, None),
]
WEAPON = 'flame+flame'

TITLE = 'Gunstar Heroes (Genesis) Improvement Patch'
NOTE = 'Two players with two flame weapons each, played by a script. Both games get the same button presses.'
LABELS = (('ORIGINAL', 'Gunstar Heroes (USA)'), ('PATCHED', 'version 1.1 of the patch'))
INTRO = ('Gunstar Heroes', 'Improvement Patch for the Genesis, version 1.1',
         ['Much less slowdown in two-player games',
          "The game itself isn't changed"],
         'The original and the patched game side by side, in BlastEm')
OUTRO = ('Gunstar Heroes (Genesis) Improvement Patch',
         ['A patch for the ROM of the US release.',
          "It makes the game's own code do the same work in less time,",
          'so the game slows down far less often with two players.',
          'Late frames across the whole game, two players with flame:',
          '6.7% in the original, 0.15% with the patch.',
          "How the game plays isn't changed."],
         ['Each fight was played by a script, with no cheats and the same button presses in both games.',
          'Two players, each with two flame weapons. Sound: the patched game.'])

FPS = 59.9227                                       # an NTSC Genesis's video frames a second
W, H = 1920, 1080
SURFACE, PANEL, TRACK, GRID = (18, 18, 17), (26, 26, 25), (44, 44, 41), (56, 56, 53)
INK, INK2, INK3 = (240, 239, 236), (195, 194, 183), (133, 132, 125)
COLORS = ((217, 89, 38), (57, 135, 229))            # the original's, the patched game's
COL_X, COL_W, GAME_Y, GAME_H = (48, 976), 896, 132, 672     # 896 by 672 is the game's 4:3
PANEL_Y, PANEL_H = 820, 232
HISTORY = 600                                       # video frames in the chart: ten seconds
INTRO_S, OUTRO_S, FADE = 7.0, 14.0, 18              # the cards' seconds; a fade's video frames
STALL = 8                                           # late frames in a row beyond this are a long frame
FONT_DIR = '/usr/share/fonts/truetype/'
FONTS = {'regular': ('noto/NotoSans-Medium.ttf', 'dejavu/DejaVuSans.ttf'),
         'bold': ('noto/NotoSans-SemiBold.ttf', 'dejavu/DejaVuSans-Bold.ttf'),
         'heavy': ('noto/NotoSansDisplay-ExtraBold.ttf', 'noto/NotoSans-ExtraBold.ttf', 'dejavu/DejaVuSans-Bold.ttf')}
_fonts = {}


def font(weight, size):
    if (weight, size) not in _fonts:
        path = next((FONT_DIR + p for p in FONTS[weight] if os.path.exists(FONT_DIR + p)), None)
        _fonts[weight, size] = ImageFont.truetype(path, size) if path else ImageFont.load_default()
    return _fonts[weight, size]


# ---- playing a fight ----

def play(rom, movie_path, shoot=None, pictures=None, sound=None, stop=None):
    """Play a pilot's movie on a ROM (None: the original), holding the game for the loader
    as same.py does. Returns, for each video frame, how many frames of game had finished,
    and the video frames in which the loader was at work. Video frames in the range shoot are saved to pictures as PNGs, numbered from 0."""
    m = json.load(open(movie_path))
    buttons = m['buttons']
    state = movie_path + '.state'
    if rom:
        state = video.with_sample_fix(state, rom, (sound or movie_path) + f'.fixed{os.getpid()}.state')
    g = Gunstar(rom=rom, core=bot.CORES['blastem'], audio=sound)
    g.step(2)
    g.load(state)
    start = g.done
    finished, loads, held = [], [], False
    for frame in range(100000 if stop is None else stop):
        game_frame = (g.done - start) & 0xFFFF
        if game_frame >= len(buttons) - 1:
            break
        g.both(1, *buttons[game_frame])
        if g.word(same.LOADER_JOB) and not g.byte(same.LOADER_WAITS):
            loads.append(frame)
            if g.byte(same.FINISHED) == 1:
                g.poke(same.FINISHED, 0)
                held = True
        elif held:
            g.poke(same.FINISHED, 1)
            held = False
        if shoot and shoot[0] <= frame < shoot[1]:
            g.shot(os.path.join(pictures, f'{frame - shoot[0]:05d}.png'))
        finished.append((g.done - start) & 0xFFFF)
        if g.screen != PLAYING:
            break
    g.close()
    if state != movie_path + '.state':
        os.remove(state)
    return finished, loads


def movie_of(key):
    return os.path.join(FIGHTS, f'{key}-2p-{WEAPON}.json')


def timeline(job):
    key, tag, rom = job
    path = os.path.join(WORK, key, f'timeline-{tag}.json')
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(play(rom, movie_of(key)), open(path, 'w'))
    return json.load(open(path))


def before(finished, v):
    """Frames of game finished before video frame v."""
    return finished[v - 1] if v > 0 else 0


def lates(finished, loads):
    """For each video frame, 1 if no frame of game finished in it; 0 while the loader is at
    work, and -1 in the game's long frames."""
    late = [int(before(finished, v) == finished[v]) for v in range(len(finished))]
    for v in loads:
        late[v] = 0
    v = 0
    while v < len(late):
        if late[v]:
            end = v
            while end < len(late) and late[end]:
                end += 1
            if end - v > STALL:
                late[v:end] = [-1] * (end - v)
            v = end
        else:
            v += 1
    return late


def stretch(original, loads, patched, n, start):
    """Where a scene of n video frames starts in each run: the same frame of game."""
    late = lates(original, loads)

    def patched_start(v):
        game = before(original, v)
        return next((i for i in range(len(patched)) if before(patched, i) >= game), None)

    def fits(v):
        p = patched_start(v)
        return v + n <= len(original) and p is not None and p + n <= len(patched)

    if start is not None:
        v = round(start * FPS)
        if not fits(v):
            raise SystemExit(f'a scene of {n} frames starting at {start} s runs past the end of the fight')
        return v, patched_start(v)
    best = None
    for v in range(0, len(original) - n + 1, 20):
        window = late[v:v + n]
        score = sum(x for x in window if x > 0) - 100000 * (min(window) < 0)
        if fits(v) and (best is None or score > best[0]):
            best = (score, v)
    if best is None:
        raise SystemExit('the fight is shorter than the scene asked for')
    return best[1], patched_start(best[1])


def capture(job):
    """Take a scene's pictures on one ROM, and on the patched ROM its sound."""
    key, tag, rom, v0, n, lead, tail = job
    folder = os.path.join(WORK, key, tag)
    mark = os.path.join(WORK, key, f'{tag}.json')
    wanted = dict(v0=v0, n=n, lead=lead, tail=tail)
    if os.path.exists(mark) and all(json.load(open(mark)).get(k) == v for k, v in wanted.items()):
        return json.load(open(mark))
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    sound = os.path.join(WORK, key, f'{tag}.pcm') if rom else None
    if sound and os.path.exists(sound):
        os.remove(sound)
    finished, _ = play(rom, movie_of(key), shoot=(v0, v0 + n), pictures=folder, sound=sound, stop=v0 + n + tail)
    expected, _ = timeline((key, tag, rom))
    if finished != expected[:len(finished)]:
        raise RuntimeError(f'{key} {tag}: the second run was not the first one again')
    done = dict(wanted, frames=len(finished))
    if sound:
        # The file holds everything the core played, from two frames before the state was loaded.
        samples = np.fromfile(sound, dtype='<i2').reshape(-1, 2)
        per_frame = len(samples) / (len(finished) + 2)
        cut = samples[round((v0 - lead + 2) * per_frame):]
        cut.tofile(sound)
        done.update(per_frame=per_frame, rate=per_frame * FPS)
    json.dump(done, open(mark, 'w'))
    return done


# ---- drawing ----

def picture(path):
    """One of the runner's pictures (the game's 320 by 224, doubled) at 896 by 672."""
    im = Image.open(path).convert('RGB')
    return im.resize((1280, 896), Image.NEAREST).resize((COL_W, GAME_H), Image.LANCZOS)


def right(d, x, y, text, f, fill):
    d.text((x - d.textlength(text, font=f), y), text, font=f, fill=fill)


def centred(d, y, text, f, fill):
    d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)


def chart_box(x):
    return x + 548, PANEL_Y + 54, 286, 136


def base(scene_title):
    """Everything in a scene's picture that doesn't change from frame to frame."""
    im = Image.new('RGB', (W, H), SURFACE)
    d = ImageDraw.Draw(im)
    d.text((48, 26), TITLE, font=font('bold', 40), fill=INK)
    right(d, W - 48, 22, scene_title, font('bold', 28), INK)
    right(d, W - 48, 64, NOTE, font('regular', 17), INK3)
    for i, x in enumerate(COL_X):
        name, what = LABELS[i]
        d.text((x, 94), name, font=font('bold', 22), fill=INK)
        d.text((x + d.textlength(name, font=font('bold', 22)) + 14, 97), what, font=font('regular', 19), fill=INK3)
        if i:
            right(d, x + COL_W, 97, 'the sound is from this side', font('regular', 19), INK3)
        d.rounded_rectangle((x, PANEL_Y, x + COL_W - 1, PANEL_Y + PANEL_H - 1), radius=8, fill=PANEL)
        d.text((x + 28, PANEL_Y + 168), 'frames per second', font=font('regular', 18), fill=INK2)
        d.rounded_rectangle((x + 216, PANEL_Y + 32, x + 229, PANEL_Y + 45), radius=3, fill=COLORS[i])
        d.text((x + 240, PANEL_Y + 22), 'Speed', font=font('bold', 22), fill=INK)
        d.text((x + 312, PANEL_Y + 27), 'in this scene', font=font('regular', 17), fill=INK3)
        d.text((x + 216, PANEL_Y + 118), 'LATE FRAMES', font=font('bold', 14), fill=INK3)
        d.text((x + 366, PANEL_Y + 118), 'GAME PLAYED', font=font('bold', 14), fill=INK3)
        gx, gy, gw, gh = chart_box(x)
        d.text((gx, PANEL_Y + 18), 'FRAMES PER SECOND', font=font('bold', 15), fill=INK2)
        for value in (0, 30, 60):
            y = gy + gh - round(gh * value / 60)
            d.line((gx, y, gx + gw, y), fill=GRID, width=1)
            d.text((gx + gw + 8, y - 9), str(value), font=font('regular', 14), fill=INK3)
        d.text((gx, gy + gh + 8), '10 seconds ago', font=font('regular', 14), fill=INK3)
        right(d, gx + gw, gy + gh + 8, 'now', font('regular', 14), INK3)
    return im


def per_second(finished, v):
    """Frames of game finished in the 60 video frames ending with v."""
    if v < 60:
        return min(60, round(finished[v] * 60 / (v + 1)))
    return min(60, finished[v] - finished[v - 60])


def clock(game_frames):
    seconds = game_frames / 60
    return f'{int(seconds // 60)}:{seconds % 60:04.1f}'


def draw_side(im, d, i, finished, v0, k, shot):
    """One side of the picture at the scene's video frame k."""
    x = COL_X[i]
    v = v0 + k
    im.paste(shot, (x, GAME_Y))
    played = finished[v] - before(finished, v0)
    late = k + 1 - played
    d.text((x + 26, PANEL_Y + 14), f'{per_second(finished, v)}', font=font('heavy', 112), fill=INK)
    speed = min(1.0, played / (k + 1))
    right(d, x + 506, PANEL_Y + 22, f'{100 * speed:.0f}%', font('bold', 22), INK)
    d.rounded_rectangle((x + 216, PANEL_Y + 62, x + 506, PANEL_Y + 73), radius=6, fill=TRACK)
    d.rounded_rectangle((x + 216, PANEL_Y + 62, x + 216 + max(12, round(290 * speed)), PANEL_Y + 73), radius=6, fill=COLORS[i])
    d.text((x + 216, PANEL_Y + 138), f'{max(0, late):,}', font=font('bold', 34), fill=INK)
    d.text((x + 366, PANEL_Y + 138), clock(played), font=font('bold', 34), fill=INK)
    gx, gy, gw, gh = chart_box(x)
    S = 3
    mask = Image.new('L', (gw * S, gh * S), 0)
    points = [((gw - (k - j) * gw / HISTORY) * S, (gh - gh * per_second(finished, v0 + j) / 60) * S)
              for j in range(max(0, k - HISTORY), k + 1)]
    if len(points) > 1:
        ImageDraw.Draw(mask).line(points, fill=255, width=2 * S, joint='curve')
    im.paste(COLORS[i], (gx, gy - 1), mask.resize((gw, gh), Image.LANCZOS))


def faded(im, amount):
    return im if amount >= 1 else Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), im, max(0.0, amount))


def scene_picture(scene, k, static=None):
    key, title, v0s, n, timelines = scene
    im = (static or base(title)).copy()
    d = ImageDraw.Draw(im)
    for i, tag in enumerate(('original', 'patched')):
        shot = picture(os.path.join(WORK, key, tag, f'{k:05d}.png'))
        draw_side(im, d, i, timelines[i], v0s[i], k, shot)
    return faded(im, min(k + 1, n - k) / FADE)


def backdrop(path, dim=0.28, blur=6):
    """A picture of the game filling the screen, blurred and darkened."""
    im = Image.open(path).convert('RGB').resize((W, W * 3 // 4), Image.LANCZOS)
    top = (im.height - H) // 3
    im = im.crop((0, top, W, top + H)).filter(ImageFilter.GaussianBlur(blur))
    return Image.blend(Image.new('RGB', (W, H), SURFACE), im, dim)


def intro_card(bg):
    im = backdrop(bg)
    d = ImageDraw.Draw(im)
    title, sub, lines, note = INTRO
    centred(d, 250, title.upper(), font('heavy', 150), INK)
    centred(d, 440, sub, font('regular', 44), INK2)
    y = 590
    for line in lines:
        centred(d, y, line, font('bold', 46), INK)
        y += 72
    centred(d, 900, note, font('regular', 32), INK3)
    return im


def outro_card(bg):
    im = backdrop(bg, dim=0.2)
    d = ImageDraw.Draw(im)
    title, lines, small = OUTRO
    centred(d, 150, title, font('heavy', 80), INK)
    y = 330
    for line in lines:
        centred(d, y, line, font('regular', 42), INK)
        y += 64
    y += 70
    for line in small:
        centred(d, y, line, font('regular', 30), INK2)
        y += 50
    return im


# ---- putting it together ----

def encode(path, pictures):
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-framerate', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'medium',
                          '-pix_fmt', 'yuv420p', '-video_track_timescale', '600000', path], stdin=subprocess.PIPE)
    for im in pictures:
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError('ffmpeg failed')


def scene_segment(scene):
    key, title, v0s, n, timelines = scene
    static = base(title)
    path = os.path.join(WORK, f'scene-{key}.mp4')
    encode(path, (scene_picture(scene, k, static) for k in range(n)))
    return path


def card_segment(job):
    name, seconds = job
    card = Image.open(os.path.join(WORK, f'{name}.png')).convert('RGB')
    n = round(seconds * FPS)
    path = os.path.join(WORK, f'{name}.mp4')
    encode(path, (faded(card, min(k + 1, n - k) / (2 * FADE)) for k in range(n)))
    return path


def sound_track(scenes, marks):
    """The patched game's sound: each scene's own, the first scene's fight under the title
    card, and the last scene's going on under the end card as it fades."""
    rate = marks[0]['rate']
    parts = []

    def ramp(n, up):
        r = np.linspace(0.0, 1.0, n)[:, None]
        return r if up else r[::-1]

    for i, ((key, title, v0s, n, timelines), mark) in enumerate(zip(scenes, marks)):
        data = np.fromfile(os.path.join(WORK, key, 'patched.pcm'), dtype='<i2').reshape(-1, 2).astype(np.float32)
        per = mark['per_frame']
        lead = mark['lead']
        if i == 0:
            want = round(INTRO_S * FPS) * per
            got = data[:round(lead * per)]
            part = np.zeros((round(want), 2), np.float32)
            part[len(part) - len(got):] = got[-len(part):]
            fade = min(len(got), round(2.0 * rate))
            part[len(part) - len(got):len(part) - len(got) + fade] *= ramp(fade, True)
            parts.append(part)
        part = data[round(lead * per):round((lead + n) * per)].copy()
        fade = round(FADE / FPS * rate)
        if i:
            part[:fade] *= ramp(fade, True)
        if i < len(scenes) - 1:
            part[-fade:] *= ramp(fade, False)
        parts.append(part)
        if i == len(scenes) - 1:
            got = data[round((lead + n) * per):]
            part = np.zeros((round(round(OUTRO_S * FPS) * per), 2), np.float32)
            got = got[:len(part)]
            fade = min(len(got), round(8.0 * rate))
            got = got[:fade] * ramp(fade, False)
            part[:len(got)] = got
            parts.append(part)
    path = os.path.join(WORK, 'sound.pcm')
    np.concatenate(parts).clip(-32768, 32767).astype('<i2').tofile(path)
    return path, rate


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rom', default=PATCHED)
    ap.add_argument('--cards', action='store_true', help='only the cards, as PNGs')
    ap.add_argument('--still', help='SCENE:SECONDS, one picture as a PNG (scenes count from 1)')
    ap.add_argument('--again', action='store_true', help='record the fights afresh')
    ap.add_argument('--jobs', type=int, default=12)
    ap.add_argument('--out', default=os.path.join(OUT, 'gunstar-reel.mp4'))
    a = ap.parse_args()
    if a.again:
        shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK, exist_ok=True)
    for key, *_ in SCENES:
        if not os.path.exists(movie_of(key)):
            sys.exit(f'{movie_of(key)} is missing: tools/harness/fights.py flies the fights')
    roms = (('original', None), ('patched', a.rom))

    with ProcessPoolExecutor(a.jobs) as pool:
        lines = list(pool.map(timeline, [(key, tag, rom) for key, *_ in SCENES for tag, rom in roms]))
        scenes, jobs = [], []
        for s, (key, title, seconds, start) in enumerate(SCENES):
            (original, loads), (patched, _) = lines[2 * s], lines[2 * s + 1]
            n = round(seconds * FPS)
            v0s = stretch(original, loads, patched, n, start)
            scenes.append((key, title, v0s, n, (original, patched)))
            lead = min(v0s[1], round(INTRO_S * FPS)) if s == 0 else 0
            tail = round(OUTRO_S * FPS) if s == len(SCENES) - 1 else 0
            jobs += [(key, 'original', None, v0s[0], n, 0, 0), (key, 'patched', a.rom, v0s[1], n, lead, tail)]
            counts = []
            for finished, v0 in zip((original, patched), v0s):
                played = finished[v0 + n - 1] - before(finished, v0)
                counts.append(f'{n - played} late, {played / 60:.1f} s of game')
            print(f'{key} {title}: {seconds} s from {v0s[0] / FPS:.1f} s into the original\'s run '
                  f'(frame {before(original, v0s[0])} of game); original {counts[0]}; patched {counts[1]}', flush=True)
        marks = list(pool.map(capture, jobs))[1::2]

        middle = scenes[min(3, len(scenes) - 1)]
        intro_card(os.path.join(WORK, middle[0], 'patched', f'{middle[3] // 2:05d}.png')).save(os.path.join(WORK, 'intro.png'))
        outro_card(os.path.join(WORK, scenes[0][0], 'patched', f'{scenes[0][3] // 2:05d}.png')).save(os.path.join(WORK, 'outro.png'))
        if a.cards:
            print(os.path.join(WORK, 'intro.png'))
            print(os.path.join(WORK, 'outro.png'))
            return
        if a.still:
            s, seconds = a.still.split(':')
            path = os.path.join(WORK, f'still-{s}-{seconds}.png')
            scene_picture(scenes[int(s) - 1], round(float(seconds) * FPS)).save(path)
            print(path)
            return

        cards = pool.map(card_segment, [('intro', INTRO_S), ('outro', OUTRO_S)])
        segments = list(pool.map(scene_segment, scenes))
        first, last = cards
    sound, rate = sound_track(scenes, marks)
    listing = os.path.join(WORK, 'segments.txt')
    open(listing, 'w').write(''.join(f"file '{p}'\n" for p in [first] + segments + [last]))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', listing,
                    '-f', 's16le', '-ar', str(round(rate)), '-ac', '2', '-i', sound,
                    '-c:v', 'copy', '-af', 'aresample=48000', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    '-movflags', '+faststart', a.out], check=True)
    print(f'wrote {a.out}')


if __name__ == '__main__':
    main()
