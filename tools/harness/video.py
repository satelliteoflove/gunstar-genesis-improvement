#!/usr/bin/env python3
"""Record the same stretch of the game on the original and on a patched ROM, as video.

    tools/harness/video.py --stage 5 --section 7 --players 2 --weapon flame [--frames 3600]
                           [--rom ROM] [--style right] [--out scratch/video/NAME]

Both ROMs start from one saved state and are given the same buttons for the same frame of
game, as in same.py, so they play the same game. Each is recorded for the same number of
video frames, which is the same length of real time. Where the original runs late it falls
behind, and the patched game gets further in the time.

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


def record(rom, a, state, folder, tag):
    """Play a.frames video frames. Returns the pictures' folder, the sound file, and for
    each video frame how many frames of game had finished."""
    pictures = os.path.join(folder, tag)
    os.makedirs(pictures, exist_ok=True)
    sound = os.path.join(folder, f'{tag}.pcm')
    g = Gunstar(rom=rom, core=bot.CORES['blastem'], audio=sound)
    g.step(2)
    g.load(state)
    before = os.path.getsize(sound) if os.path.exists(sound) else 0
    start = g.done
    finished = []
    for frame in range(a.frames):
        game_frame = (g.done - start) & 0xFFFF
        rnd = random.Random(a.seed * 100003 + game_frame // 60)
        buttons = rnd.choice(bot.STYLES[a.style])
        buttons2 = rnd.choice(bot.STYLES[a.style]) if a.players == 2 else ''
        g.both(1, buttons, buttons2)
        g.shot(os.path.join(pictures, f'{frame:05d}.png'))
        finished.append((g.done - start) & 0xFFFF)
        if g.screen != PLAYING:
            break
    g.close()
    return pictures, sound, before, finished


def caption(draw, x, name, color, finished, frame, fonts):
    seconds = finished / 60
    late = frame + 1 - finished
    draw.text((x + 14, H + HEAD + 8), name, font=fonts[0], fill=color)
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
    ap.add_argument('--out')
    a = ap.parse_args()
    a.rom_a, a.core_a, a.mortal = None, 'blastem', False
    name = a.out or os.path.join(ROOT, 'scratch', 'video', f'{a.stage}-{a.section:02d}-{a.players}p-{a.weapon}')
    folder = name + '-work'
    os.makedirs(folder, exist_ok=True)
    state = os.path.join(folder, 'start.state')
    same.starting_state(a, state)
    runs = [record(None, a, state, folder, 'original'), record(a.rom, a, state, folder, 'patched')]
    frames = min(len(run[3]) for run in runs)

    # Each alone, with its own sound. The sound file holds everything the core played,
    # so the samples from before the state was loaded are skipped.
    for (pictures, sound, before, finished), tag in zip(runs, ('original', 'patched')):
        samples = (os.path.getsize(sound) - before) // 4
        rate = round(samples / len(finished) * float(FPS))
        encode(['-framerate', FPS, '-i', os.path.join(pictures, '%05d.png'),
                '-f', 's16le', '-ar', str(rate), '-ac', '2', '-skip_initial_bytes', str(before), '-i', sound,
                '-frames:v', str(frames), '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p',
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
                sheet.paste(Image.open(os.path.join(run[0], f'{frame:05d}.png')).convert('RGB'), (i * W, HEAD))
                caption(draw, i * W, label, color, run[3][frame], frame, fonts)
            draw.line((W, HEAD, W, HEAD + H + STRIP), fill=(18, 18, 18), width=2)
            yield sheet.tobytes()

    encode(['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{2 * W}x{HEAD + H + STRIP}', '-framerate', FPS, '-i', '-',
            '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', f'{name}-side-by-side.mp4'],
           pictures_side_by_side())

    for run, tag in zip(runs, ('original', 'patched')):
        finished = run[3][frames - 1]
        print(f'{tag}: {frames} video frames ({frames / float(FPS):.0f} seconds), {finished} frames of game, '
              f'{frames - finished} late ({100 * finished / frames:.0f}% speed)')
        for f in os.listdir(run[0]):
            os.remove(os.path.join(run[0], f))
        os.rmdir(run[0])
        os.remove(run[1])
    os.remove(state)
    os.rmdir(folder)
    print(f'wrote {name}-side-by-side.mp4, {name}-original.mp4, {name}-patched.mp4')


if __name__ == '__main__':
    main()
