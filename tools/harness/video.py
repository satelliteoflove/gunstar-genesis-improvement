#!/usr/bin/env python3
"""Record the same stretch of the game on the original and on a patched ROM, as video.

    tools/harness/video.py --stage 5 --section 7 --players 2 --weapon flame [--frames 3600]
                           [--rom ROM] [--style right] [--out scratch/video/NAME]

Both ROMs start from one saved state and are given the same buttons for the same frame of
game, as in same.py, so they play the same game. Each is recorded for the same number of
video frames, which is the same length of real time. Where the original runs late it falls
behind, and the patched game gets further in the time.

The saved state is the original's, and it carries the original's copy of the Z80's
sample player, which the game loads only when the machine is switched on. So that the
patched game is heard as it is from power-on, the fix patch/sample_end.s makes to that
program is written into the state the patched ROM starts from (if the ROM has the fix).

With --movie the buttons come from a file a pilot wrote (one entry for each frame of
game, and the state it starts from beside it as FILE.state), each ROM is recorded until the
movie ends, and the game is held for the loader as same.py holds it, so that both play
the movie's game exactly. The one that finishes first then stands still in the side-by-side
picture while the other catches up.

Writes NAME-side-by-side.mp4 (the two next to each other, with each one's game clock and
count of late frames underneath, no sound), and NAME-original.mp4 and NAME-patched.mp4
(each alone, with its own sound). They show the game, so they go in scratch/, which git
ignores. Needs ffmpeg.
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
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FPS = '59.9227'                                   # an NTSC Genesis's video frames a second
W, H = 640, 448                                   # the runner's pictures: 320 by 224, doubled
STRIP, HEAD = 76, 44
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


# patch/sample_end.s: the Z80's unguarded write at 0156 becomes a jump to 1F28, where the
# same write is done with the "write under way" flag set around it.
FAULT, SPARE = 0x0156, 0x1F28
UNGUARDED = bytes.fromhex('2100403 62b233600'.replace(' ', ''))
GUARDED = bytes.fromhex('3e80 32fd1f 210040 362b 23 3600 af 32fd1f c35e01'.replace(' ', ''))


def with_sample_fix(state, rom, path):
    """A copy of a BlastEm state with the Z80's program changed as the ROM changes it at
    power-on. Returns the copy's path, or the state's own if the ROM hasn't the fix or the
    state doesn't hold the program as expected."""
    if GUARDED not in open(rom, 'rb').read():
        return state
    data = bytearray(open(state, 'rb').read())
    at = 8
    while at + 6 <= len(data):
        number, length = data[at] << 8 | data[at + 1], int.from_bytes(data[at + 2:at + 6], 'big')
        if not number and not length:
            break
        if number == 11 and length == 0x2001:           # the Z80's RAM, after one byte
            ram = at + 6 + 1
            if (data[ram + FAULT:ram + FAULT + 8] != UNGUARDED
                    or any(data[ram + SPARE:ram + SPARE + len(GUARDED)])):
                return state
            data[ram + FAULT:ram + FAULT + 3] = bytes([0xC3, SPARE & 0xFF, SPARE >> 8])
            data[ram + SPARE:ram + SPARE + len(GUARDED)] = GUARDED
            open(path, 'wb').write(data)
            return path
        at += 6 + length
    return state


def record(rom, a, state, folder, tag, movie=None):
    """Play a.frames video frames, or a movie to its end. Returns the pictures' folder, the
    sound file, and for each video frame how many frames of game had finished."""
    pictures = os.path.join(folder, tag)
    os.makedirs(pictures, exist_ok=True)
    sound = os.path.join(folder, f'{tag}.pcm')
    g = Gunstar(rom=rom, core=bot.CORES['blastem'], audio=sound)
    g.step(2)
    g.load(state)
    before = os.path.getsize(sound) if os.path.exists(sound) else 0
    start = g.done
    finished = []
    held = False
    for frame in range(a.frames if movie is None else 100000):
        game_frame = (g.done - start) & 0xFFFF
        if movie is None:
            rnd = random.Random(a.seed * 100003 + game_frame // 60)
            buttons = rnd.choice(bot.STYLES[a.style])
            buttons2 = rnd.choice(bot.STYLES[a.style]) if a.players == 2 else ''
        else:
            if game_frame >= len(movie) - 1:
                break
            buttons, buttons2 = movie[game_frame]
        g.both(1, buttons, buttons2)
        if movie is not None:                         # hold the game for the loader, as same.py does
            if g.word(same.LOADER_JOB) and not g.byte(same.LOADER_WAITS):
                if g.byte(same.FINISHED) == 1:
                    g.poke(same.FINISHED, 0)
                    held = True
            elif held:
                g.poke(same.FINISHED, 1)
                held = False
        g.shot(os.path.join(pictures, f'{frame:05d}.png'))
        finished.append((g.done - start) & 0xFFFF)
        if g.screen != PLAYING:
            break
    g.close()
    return pictures, sound, before, finished


def caption(draw, x, name, color, finished, frame, fonts, ended=None):
    seconds = finished / 60
    late = frame + 1 - finished
    draw.text((x + 14, H + HEAD + 8), name, font=fonts[0], fill=color)
    if ended is not None:
        draw.text((x + 170, H + HEAD + 10), f'finished after {ended / float(FPS):.1f} seconds', font=fonts[1], fill=color)
    draw.text((x + 14, H + HEAD + 40), f'game clock {int(seconds // 60)}:{seconds % 60:04.1f}', font=fonts[1], fill=(235, 235, 235))
    draw.text((x + 250, H + HEAD + 40), f'late frames {late:,}', font=fonts[1], fill=(235, 235, 235))
    speed = 100 * finished / (frame + 1)
    draw.text((x + 440, H + HEAD + 40), f'speed {speed:.0f}%', font=fonts[1], fill=(235, 235, 235))


def encode(command, feed=None):
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error'] + command, stdin=subprocess.PIPE if feed else None)
    if feed:
        for chunk in feed:
            p.stdin.write(chunk)
        p.stdin.close()
    if p.wait():
        raise RuntimeError('ffmpeg failed')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom', default=os.path.join(ROOT, 'build', 'gunstar-patched.md'))
    ap.add_argument('--stage', type=int, default=5)
    ap.add_argument('--section', type=int, default=7)
    ap.add_argument('--players', type=int, default=2, choices=(1, 2))
    ap.add_argument('--weapon', default='flame')
    ap.add_argument('--style', default='right', choices=sorted(bot.STYLES))
    ap.add_argument('--frames', type=int, default=3600, help='video frames to record: 3600 is a minute')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--title')
    ap.add_argument('--movie', help="a pilot's movie to play, in place of the scripted buttons")
    ap.add_argument('--out')
    a = ap.parse_args()
    a.rom_a, a.core_a, a.mortal = None, 'blastem', False
    movie = None
    if a.movie:
        import json
        import shutil
        loaded = json.load(open(a.movie))
        movie, a.players, a.weapon = loaded['buttons'], loaded['players'], loaded['weapon']
        a.stage, a.section = loaded.get('stage', 5), loaded.get('section', 7)
    name = a.out or os.path.join(ROOT, 'scratch', 'video', f'{a.stage}-{a.section:02d}-{a.players}p-{a.weapon}')
    folder = name + '-work'
    os.makedirs(folder, exist_ok=True)
    state = os.path.join(folder, 'start.state')
    if movie:
        shutil.copy(a.movie + '.state', state)
    else:
        same.starting_state(a, state)
    fixed = with_sample_fix(state, a.rom, os.path.join(folder, 'start-fixed.state'))
    print('the patched ROM starts with the sample player ' + ('fixed, as from power-on' if fixed != state else "as the original's state has it"))
    runs = [record(None, a, state, folder, 'original', movie), record(a.rom, a, fixed, folder, 'patched', movie)]
    frames = max(len(run[3]) for run in runs) if movie else min(len(run[3]) for run in runs)

    # Each alone, with its own sound. The sound file holds everything the core played,
    # so the samples from before the state was loaded are skipped.
    for (pictures, sound, before, finished), tag in zip(runs, ('original', 'patched')):
        samples = (os.path.getsize(sound) - before) // 4
        rate = round(samples / len(finished) * float(FPS))
        encode(['-framerate', FPS, '-i', os.path.join(pictures, '%05d.png'),
                '-f', 's16le', '-ar', str(rate), '-ac', '2', '-skip_initial_bytes', str(before), '-i', sound,
                '-frames:v', str(min(frames, len(finished))), '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                '-vf', 'scale=iw:ih:flags=neighbor', '-c:a', 'aac', '-b:a', '160k', '-shortest', f'{name}-{tag}.mp4'])

    # The two side by side.
    fonts = (ImageFont.truetype(BOLD, 22), ImageFont.truetype(FONT, 20), ImageFont.truetype(BOLD, 20))
    title = a.title or (f'Stage {a.stage + 1}, section {a.section}: {a.players} player{"s" if a.players > 1 else ""} '
                        f'with {a.weapon}, the same button presses in both')

    def pictures_side_by_side():
        for frame in range(frames):
            sheet = Image.new('RGB', (2 * W, HEAD + H + STRIP), (18, 18, 18))
            draw = ImageDraw.Draw(sheet)
            draw.text((14, 10), title, font=fonts[2], fill=(235, 235, 235))
            for i, (run, label, color) in enumerate(zip(runs, ('ORIGINAL', 'PATCHED'), ((170, 170, 170), (90, 160, 240)))):
                last = len(run[3]) - 1                # a run that has ended stands still
                shown = min(frame, last)
                sheet.paste(Image.open(os.path.join(run[0], f'{shown:05d}.png')).convert('RGB'), (i * W, HEAD))
                caption(draw, i * W, label, color, run[3][shown], shown, fonts, last + 1 if frame > last else None)
            draw.line((W, HEAD, W, HEAD + H + STRIP), fill=(18, 18, 18), width=2)
            yield sheet.tobytes()

    encode(['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{2 * W}x{HEAD + H + STRIP}', '-framerate', FPS, '-i', '-',
            '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', f'{name}-side-by-side.mp4'],
           pictures_side_by_side())

    for run, tag in zip(runs, ('original', 'patched')):
        video = min(frames, len(run[3]))
        finished = run[3][video - 1]
        print(f'{tag}: {video} video frames ({video / float(FPS):.1f} seconds), {finished} frames of game, '
              f'{video - finished} late ({100 * finished / video:.0f}% speed)')
        for f in os.listdir(run[0]):
            os.remove(os.path.join(run[0], f))
        os.rmdir(run[0])
        os.remove(run[1])
    os.remove(state)
    if fixed != state:
        os.remove(fixed)
    os.rmdir(folder)
    print(f'wrote {name}-side-by-side.mp4, {name}-original.mp4, {name}-patched.mp4')


if __name__ == '__main__':
    main()
