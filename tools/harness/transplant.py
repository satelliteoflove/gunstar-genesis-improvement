#!/usr/bin/env python3
"""transplant.py MOVIE ROM FRAME FRAMES PROF TRACE_STATE: profile a stretch of a BlastEm movie.

    tools/harness/transplant.py scratch/fights/5-07-2p-flame+flame.json build/gunstar-patched.md \\
        1225 60 scratch/prof/x.prof scratch/boss/trace-5-07-2p.json.state

A pilot's movie made on BlastEm can't be played on the profiling core: the two cores' saved states don't fit
each other, and a fight flown afresh on the profiling core goes its own way. This plays the movie on BlastEm
to FRAME of game, copies the 68000's RAM (all but the stack) into the profiling core, which has been started
in the same section from TRACE_STATE (the state beside a movie that pilot.py --core trace made there), and
plays the movie's buttons on from there for FRAMES of game with the profiler on.

The copy lands in the middle of a frame's work on the profiling core, so the game there isn't exactly the
movie's from then on. It reports how alike the two are at the end; in the one use so far 97.8% of the game's
memory matched after 60 frames. Video memory and the sound chips aren't copied, so the picture and the sound
are wrong, which doesn't change where the 68000's time goes. For finding out what is slow, not for proof.
"""
import sys, os, json, struct
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot, same
from gunstar import Gunstar

movie_path, rom, frame, frames, prof = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
trace_state = sys.argv[6]
m = json.load(open(movie_path)); b = m['buttons']

def blast(to):
    g = Gunstar(rom=rom, core=bot.CORES['blastem']); g.step(2); g.load(movie_path + '.state')
    start = g.done; held = False; out = {}
    while True:
        f = (g.done - start) & 0xFFFF
        if f >= to[-1] and g.byte(same.FINISHED) == 1: out[to[-1]] = g.ram; break
        if f in to and f not in out and g.byte(same.FINISHED) == 1: out[f] = g.ram
        g.both(1, *b[f])
        if g.word(same.LOADER_JOB) and not g.byte(same.LOADER_WAITS):
            if g.byte(same.FINISHED) == 1: g.poke(same.FINISHED, 0); held = True
        elif held: g.poke(same.FINISHED, 1); held = False
    g.close(); return out

rams = blast([frame, frame + frames])
src = rams[frame]
t = Gunstar(rom=rom, core=bot.CORES['trace']); t.step(2); t.load(trace_state); t.both(30)
now = t.ram
n = 0
for a in range(0x10000):
    if 0xFD00 <= a < 0xFF00: continue
    if now[a] != src[a]:
        t._answer(f'poke {a | 0xFF0000:x} {src[a]:x}'); n += 1
print(f'copied {n} bytes into the profiling core')
t.both(1, *b[frame])
base = t.done
t._answer(f'prof {os.path.abspath(prof)}0'); t._answer(f'calls {os.path.abspath(prof)}.calls0')
video = 0
while ((t.done - base) & 0xFFFF) < frames:
    f = frame + ((t.done - base) & 0xFFFF)
    t.both(1, *b[min(f, len(b) - 1)]); video += 1
t._answer(f'prof {os.path.abspath(prof)}'); t._answer(f'calls {os.path.abspath(prof)}.calls')
end = t.ram
want = rams[frame + frames]
def objs(ram):
    return [struct.unpack('>H', ram[0xC800 + r * 0x60:0xC802 + r * 0x60])[0] for r in range(64)]
same_bytes = sum(1 for a in range(0xA400, 0xE000) if end[a] == want[a])
print(f'{frames} frames of game in {video} video frames; objects in use {sum(1 for o in objs(end) if o)} '
      f'(the movie has {sum(1 for o in objs(want) if o)}); {100 * same_bytes / (0xE000 - 0xA400):.1f}% of the game\'s memory A400-DFFF as the movie has it')
t.close()
