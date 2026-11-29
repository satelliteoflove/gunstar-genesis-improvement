#!/usr/bin/env python3
"""Fight the stage 6 boss by looking ahead, and write the buttons pressed as a movie.

    tools/harness/pilot.py [--players 2] [--weapon flame+flame] [--reach 80] [--out FILE] [--limit GAME_FRAMES]
    tools/harness/pilot_replay.py FILE build/gunstar-patched.md      # the same fight on both ROMs, compared
    tools/harness/video.py --movie FILE                              # and recorded side by side

No memory is written during the fight. At each decision the emulator's state is kept, each
candidate plan (a direction to face, a direction to move) is played ahead for a short while,
the outcomes are scored (vitality lost, damage done to the boss, how well placed the ship
is), the state is put back, and the best plan's buttons are played for the next few frames
of game. The movie is one line of buttons for each frame of game, so it can be played back
on any ROM that plays the same game. The state the fight starts from is saved beside the
movie as FILE.state (it holds the game, so both belong in scratch/). The start is the boss
section's saved state with the weapons written into the players' slots and the vitality
left as it is, 100 each.

In this stage the game makes player 2's ship immune to enemy attacks (docs/notes/shooter.md,
section 7), so only player 1 is scored on avoiding them.

The game is held for the loader while the movie is made and when it is played back, as
same.py holds it, so that a frame of game is the same moment on every ROM. Without that the
boss's script, which waits on loads, runs a frame or two apart on a faster ROM and the
movie's buttons no longer fit.
"""
import argparse, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot, same
from gunstar import Gunstar, PLAYING
from play import Game

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIRS = ['UP', 'DOWN', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'DOWN+LEFT', 'DOWN+RIGHT']
VEC = {'': (0, 0), 'UP': (0, -1), 'DOWN': (0, 1), 'LEFT': (-1, 0), 'RIGHT': (1, 0), 'UP+LEFT': (-1, -1),
       'UP+RIGHT': (1, -1), 'DOWN+LEFT': (-1, 1), 'DOWN+RIGHT': (1, 1)}
P1, P2, BOSS_KIND = 0xA400, 0xA600, 0x488
TURN = 2            # frames of game with a direction and no fire, to face that way
DECIDE = 8          # frames of game between decisions
AHEAD = 44          # video frames looked ahead
REACH = 58          # how far from the boss's middle player 1 tries to sit (--reach)


def u16(ram, at): return ram[at] << 8 | ram[at + 1]
def s16(ram, at):
    v = u16(ram, at); return v - 0x10000 if v & 0x8000 else v


def fire(direction): return (direction + '+B') if direction else 'B'


class Plan:
    """Face a new way first (turn, a direction, or None to keep facing as now), then move one way firing."""
    def __init__(self, turn, move): self.turn, self.move = turn, move
    def buttons(self, i): return self.turn if (self.turn and i < TURN) else fire(self.move)
    def after(self): return Plan(None, self.move)
    def __repr__(self): return f'{"turn " + self.turn + ", " if self.turn else ""}{self.move or "stay"}'


PLANS = [Plan(None, m) for m in [''] + DIRS] + [Plan(d, m) for d in DIRS for m in ('', d)]


def boss(ram):
    for at in range(0xC800, 0xE000, 0x60):
        if u16(ram, at) == BOSS_KIND:
            return at
    return None


def look(ram):
    """What the score needs from a moment of the game."""
    b = boss(ram)
    out = {'vit1': s16(ram, P1 + 0x24), 'vit2': s16(ram, P2 + 0x24), 'boss': None,
           'ships': [(s16(ram, p + 0x10), s16(ram, p + 0x14)) for p in (P1, P2)]}
    if b is not None:
        out['boss'] = s16(ram, b + 0x24)
        out['open'] = bool(ram[b + 0x21] & 0x20)                         # it can be hit
        out['box'] = (s16(ram, b + 0x34), s16(ram, b + 0x30), s16(ram, b + 0x36), s16(ram, b + 0x32))   # left, top, right, bottom
        out['at'] = (s16(ram, b + 0x10), s16(ram, b + 0x14))
    hazards = []
    for at in range(0xC800, 0xE000, 0x60):
        if u16(ram, at) and ram[at + 0x21] & 0x10:                       # an attack on the players
            hazards.append((s16(ram, at + 0x3C), s16(ram, at + 0x38), s16(ram, at + 0x3E), s16(ram, at + 0x3A)))
    out['hazards'] = hazards
    return out


def gap(ship, box, half=8):
    """How far a ship (a small box about its position) is from a box: 0 if they touch."""
    x, y = ship
    dx = max(box[0] - (x + half), (x - half) - box[2], 0)
    dy = max(box[1] - (y + half), (y - half) - box[3], 0)
    return math.hypot(dx, dy)


def score(before, after, player):
    """Higher is better, for one player's choice of plan."""
    value = 0.0
    if after['boss'] is not None and before['boss'] is not None:
        value += 12 * max(0, before['boss'] - after['boss'])
    elif before['boss'] is not None:
        value += 5000                                                    # it's gone
    ship = after['ships'][player]
    if player == 0:
        lost = before['vit1'] - after['vit1']
        value -= 2500 * max(0, lost)
        if after['vit1'] <= 0:
            value -= 1e7
        for box in after['hazards']:
            value -= 6 * max(0, 28 - gap(ship, box))                     # keep clear of what can hurt
    if after['boss'] is not None:
        cx, cy = (after['box'][0] + after['box'][2]) / 2, (after['box'][1] + after['box'][3]) / 2
        if not after.get('open'):
            cx, cy = after['at']
        d = math.hypot(ship[0] - cx, ship[1] - cy)
        value -= 0.6 * abs(d - (REACH if player == 0 else REACH - 18))   # near enough for the shot to reach
    value -= 0.02 * (abs(ship[0] - 0x80 - 160) + abs(ship[1] - 0x80 - 120))   # a slight pull to the middle
    return value


class Fight:
    def __init__(self, rom, state, players):
        self.g = Gunstar(rom=rom, core=bot.CORES['blastem'])
        self.g.step(2)
        self.g.load(state)
        self.g.video = self.g.finished = 0
        self.start = self.g.done
        self.players = players
        self.held = False
        self.held_frames = 0

    def frame(self): return (self.g.done - self.start) & 0xFFFF

    def advance(self, b1, b2):
        """One video frame, holding the game for the loader as same.py does. True if it was a held frame."""
        g = self.g
        g.both(1, b1, b2 if self.players == 2 else '')
        if g.word(same.LOADER_JOB) and not g.byte(same.LOADER_WAITS):
            if g.byte(same.FINISHED) == 1:
                g.poke(same.FINISHED, 0)
                self.held = True
            if self.held:
                self.held_frames += 1
            return True
        if self.held:
            g.poke(same.FINISHED, 1)
            self.held = False
        return False

    def ahead(self, plan1, plan2):
        """Play both plans ahead from the kept state and say how things stand after."""
        g = self.g
        g.back(0)
        segments = [(4, plan1.buttons(0), plan2.buttons(0)), (AHEAD - 4, plan1.buttons(TURN), plan2.buttons(TURN))]
        for n, b1, b2 in segments:
            Game.step2(g, n, b1, b2 if self.players == 2 else '')
        return look(g.ram)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--players', type=int, default=2)
    ap.add_argument('--weapon', default='flame+flame')
    ap.add_argument('--out', default=os.path.join(ROOT, 'scratch', 'boss', 'movie.json'))
    ap.add_argument('--limit', type=int, default=12000)
    ap.add_argument('--reach', type=int, default=58)
    a = ap.parse_args()
    global REACH
    REACH = a.reach
    run = argparse.Namespace(stage=5, section=7, core_a='blastem', players=a.players, weapon=a.weapon, rom_a=None, mortal=True)
    state = a.out + '.state'
    same.starting_state(run, state)
    f = Fight(None, state, a.players)
    g = f.g
    movie = []
    plans = [Plan(None, ''), Plan(None, '')]
    began = time.time()
    gone = 0
    alive = False
    while len(movie) < a.limit and g.screen == PLAYING:
        now = look(g.ram)
        if now['vit1'] <= 0:
            print('player 1 is dead'); break
        if now['boss'] is not None and now['boss'] > 0:
            alive = True
        elif alive:
            gone += 1
            if gone > 40: break                                          # five seconds after it's beaten
        g.keep(0)
        plans = [p.after() for p in plans]
        for player in range(a.players):
            best, best_value = plans[player], None
            for candidate in PLANS:
                trial = list(plans); trial[player] = candidate
                value = score(now, f.ahead(trial[0], trial[1]), player)
                if best_value is None or value > best_value + 1e-9:
                    best, best_value = candidate, value
            plans[player] = best
        g.back(0)
        first = len(movie)
        for i in range(DECIDE):
            movie.append((plans[0].buttons(i), plans[1].buttons(i) if a.players == 2 else ''))
        g._send('ram')                                                   # the RAM as it is after the restore
        g.ram = g.runner.stdout.read(0x10000)
        while f.frame() < first + DECIDE and g.screen == PLAYING:
            n = min(f.frame(), len(movie) - 1)
            f.advance(*movie[n])
        if (first // DECIDE) % 15 == 0:
            now = look(g.ram)
            print(f'game frame {first:5} ({first / 60:5.1f} s): boss {now["boss"]}, vitality {now["vit1"]} {now["vit2"]}, '
                  f'ships {[(x - 128, y - 128) for x, y in now["ships"]]}, plans {plans}, late {g.late}, {time.time() - began:.0f} s', flush=True)
    now = look(g.ram)
    print(f'ended at game frame {f.frame()}: boss {now["boss"]}, vitality {now["vit1"]} {now["vit2"]}, video frames {g.video}, late {g.late}, held {f.held_frames}')
    json.dump({'players': a.players, 'weapon': a.weapon, 'buttons': movie[:f.frame() + 1]}, open(a.out, 'w'))
    g.close()


if __name__ == '__main__':
    main()
