#!/usr/bin/env python3
"""Play a fight properly by looking ahead, and write the buttons pressed as a movie.

    tools/harness/pilot.py --stage 5 --section 7 [--players 2] [--weapon flame+flame] [--reach 80]
                           [--out FILE] [--limit GAME_FRAMES]
    tools/harness/pilot_replay.py FILE build/gunstar-patched.md      # the same fight on both ROMs, compared
    tools/harness/video.py --movie FILE                              # and recorded side by side
    tools/harness/pilot.py --core trace --rom ROM ... --out T        # a fight to profile, on one ROM
    tools/harness/pilot_replay.py T --prof X.prof                    # and its profile

No memory is written during the fight. At each decision the emulator's state is kept, each
candidate plan (which way to move and aim, whether to jump; in a ship, which way to face) is
played ahead for a short while, the outcomes are scored (vitality lost, damage done to the
enemy, how well placed the player is), the state is put back, and the best plan's buttons
are played for the next few frames of game. The movie is one line of buttons for each frame
of game, so it can be played back on any ROM that plays the same game. The state the fight
starts from is saved beside the movie as FILE.state (it holds the game, so both belong in
scratch/). The start is the section's saved state with the weapons written into the
players' slots and the vitality left as it is.

The fight is over when the stage's script moves on (FFA950 changes), the screen changes,
a player's vitality runs out, or --limit frames of game have gone by. A room of the dice
palace is over when the board comes back.

The score knows nothing about any one boss. Damage is the fall in the vitality of
everything that isn't a player; what can hurt is whatever has the "attacks players" role;
what to stand near is whatever has the "can be shot" role. In the space shooter the game
makes player 2's ship immune to enemy attacks (docs/notes/shooter.md, section 7), so there
only player 1 is scored on avoiding them.

The game is held for the loader while the movie is made and when it is played back, as
same.py holds it, so that a frame of game is the same moment on every ROM. Without that a
boss's script, which waits on loads, runs a frame or two apart on a faster ROM and the
movie's buttons no longer fit.

The profiling core (--core trace) ends its video frames while the game is at work, so the
moment of rest that the hold and a shared starting state both depend on can't be seen
there. A fight flown on it is for profiling one ROM (--rom): it starts from that ROM's own
play to the section, isn't held for loads, and its movie fits that ROM only. Putting a
kept state back isn't exact on that core either (a game played on after it drifts from one
played straight through), so there the looking ahead is done in a second emulator, the
scout, which is handed the game's state at each decision; the game itself is never put
back, and the movie plays back exactly.
"""
import argparse, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot, same, sections
from gunstar import Gunstar, PLAYING
from play import Game

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIRS = ['UP', 'DOWN', 'LEFT', 'RIGHT', 'UP+LEFT', 'UP+RIGHT', 'DOWN+LEFT', 'DOWN+RIGHT']
P1, P2 = 0xA400, 0xA600
SHIPS = (0x3FC, 0x540)      # the players' kinds in the space shooter
IMMUNE = 0x540              # player 2's ship
EXPLOSION = 0x100
TURN = 2            # a ship: frames of game with a direction and no fire, to face that way
JUMP = 6            # on foot: frames of game the jump button is held
DECIDE = 8          # frames of game between decisions
AHEAD = 44          # video frames looked ahead
REACH = 80          # how far from its target a player tries to be (--reach)


def u16(ram, at): return ram[at] << 8 | ram[at + 1]
def s16(ram, at):
    v = u16(ram, at); return v - 0x10000 if v & 0x8000 else v


def join(*buttons): return '+'.join(b for b in buttons if b)


class Plan:
    """What one player does until the next decision.

    In a ship: face a new way first (turn: a direction held without fire), then move one
    way firing. On foot: move and aim one way firing, pressing jump first if jump is set.
    """
    def __init__(self, move, turn=None, jump=False): self.move, self.turn, self.jump = move, turn, jump
    def buttons(self, i):
        if self.turn and i < TURN:
            return self.turn
        return join(self.move, 'B', 'C' if self.jump and i < JUMP else '')
    def lead(self): return TURN if self.turn else JUMP if self.jump else 0
    def after(self): return Plan(self.move)
    def __repr__(self): return join('turn ' + self.turn if self.turn else '', 'jump' if self.jump else '', self.move or 'stay').replace('+', ' ')


SHIP_PLANS = [Plan(m) for m in [''] + DIRS] + [Plan(m, turn=d) for d in DIRS for m in ('', d)]
FOOT_PLANS = [Plan(m, jump=j) for j in (False, True) for m in [''] + DIRS]


def look(ram):
    """What the score needs from a moment of the game."""
    out = {'kinds': [u16(ram, p) for p in (P1, P2)], 'vit': [s16(ram, p + 0x24) for p in (P1, P2)],
           'at': [(s16(ram, p + 0x10), s16(ram, p + 0x14)) for p in (P1, P2)], 'step': u16(ram, sections.STEP)}
    enemy, targets, hazards = 0, [], []
    for at in [0xA800] + list(range(0xC800, 0xE000, 0x60)):
        kind = u16(ram, at)
        if not kind or kind == EXPLOSION:
            continue
        roles, vitality = ram[at + 0x21], s16(ram, at + 0x24)
        if 0 < vitality < 16000:
            enemy += vitality
        if roles & 0x20:                                                 # it can be shot: left, top, right, bottom
            targets.append((s16(ram, at + 0x34), s16(ram, at + 0x30), s16(ram, at + 0x36), s16(ram, at + 0x32), vitality))
        if roles & 0x10:                                                 # it attacks the players
            hazards.append((s16(ram, at + 0x3C), s16(ram, at + 0x38), s16(ram, at + 0x3E), s16(ram, at + 0x3A)))
    out['enemy'], out['targets'], out['hazards'] = enemy, targets, hazards
    return out


def gap(point, box, half=8):
    """How far a player (a small box about its position) is from a box: 0 if they touch."""
    x, y = point
    dx = max(box[0] - (x + half), (x - half) - box[2], 0)
    dy = max(box[1] - (y + half), (y - half) - box[3], 0)
    return math.hypot(dx, dy)


def score(before, after, player):
    """Higher is better, for one player's choice of plan."""
    value = 12.0 * max(0, before['enemy'] - after['enemy'])
    if after['step'] != before['step']:
        value += 3000                                                    # the fight moved on
    me = after['at'][player]
    if after['kinds'][player] != IMMUNE:
        lost = before['vit'][player] - after['vit'][player]
        value -= 2500 * max(0, lost)
        if after['vit'][player] <= 0 < before['vit'][player]:
            value -= 1e7
        for box in after['hazards']:
            value -= 6 * max(0, 28 - gap(me, box))                       # keep clear of what can hurt
    big = [t for t in after['targets'] if t[4] > 60] or after['targets']
    if big:
        d = min(math.hypot(me[0] - (t[0] + t[2]) / 2, me[1] - (t[1] + t[3]) / 2) for t in big)
        value -= 0.6 * abs(d - (REACH - 18 * player))                    # near enough for the shots to reach
    value -= 0.02 * (abs(me[0] - 0x80 - 160) + abs(me[1] - 0x80 - 120))  # a slight pull to the middle
    return value


class Fight:
    def __init__(self, rom, state, players, core='blastem', hold=True):
        self.hold = hold
        self.g = Gunstar(rom=rom, core=bot.CORES[core])
        self.g.step(2)
        self.g.load(state)
        self.g.video = self.g.finished = 0
        self.start = self.g.done
        self.players = players
        self.held = False
        self.held_frames = 0
        self.scout = self.g if hold else None                            # made when first needed
        self.rom, self.core, self.handover = rom, core, state + '.scout'

    def keep(self):
        """Mark the moment the plans are tried from."""
        if self.scout is self.g:
            self.g.keep(0)
        else:
            if self.scout is None:
                self.scout = Gunstar(rom=self.rom, core=bot.CORES[self.core])
                self.scout.step(2)
            self.g.save(self.handover)
            self.scout.load(self.handover)
            self.scout.keep(0)

    def resume(self):
        """Back to that moment in the game itself, once the plans have been tried."""
        if self.scout is self.g:
            g = self.g
            g.back(0)
            g._send('ram')                                               # the RAM as it is after the restore
            g.ram = g.runner.stdout.read(0x10000)

    def close(self):
        if self.scout not in (None, self.g):
            self.scout.close()
            os.remove(self.handover)
        self.g.close()

    def frame(self): return (self.g.done - self.start) & 0xFFFF

    def advance(self, b1, b2):
        """One video frame, holding the game for the loader as same.py does. True if it was a held frame."""
        g = self.g
        g.both(1, b1, b2 if self.players == 2 else '')
        if not self.hold:
            return False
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

    def ahead(self, plans):
        """Play the plans ahead from the kept state and say how things stand after."""
        g = self.scout
        g.back(0)
        cuts = sorted({2 * p.lead() for p in plans[:self.players] if p.lead()} | {AHEAD})
        done = 0
        for cut in cuts:                                                 # a late frame or two allowed for in the lead
            i = done // 2
            Game.step2(g, cut - done, plans[0].buttons(i), plans[1].buttons(i) if self.players == 2 else '')
            done = cut
        return look(g.ram)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, default=5)
    ap.add_argument('--section', type=int, default=7)
    ap.add_argument('--players', type=int, default=2)
    ap.add_argument('--weapon', default='flame+flame')
    ap.add_argument('--out')
    ap.add_argument('--limit', type=int, default=7200, help='frames of game to stop after')
    ap.add_argument('--reach', type=int, default=80)
    ap.add_argument('--until', type=lambda v: int(v, 16),
                    help="keep going until the stage's script reaches this step (hex), not just its next one")
    ap.add_argument('--core', default='blastem', choices=sorted(bot.CORES),
                    help='trace: fly it on the profiling core, so that pilot_replay.py --prof can profile it')
    ap.add_argument('--rom', help='with --core trace, the ROM to fly and profile (the original if not given)')
    a = ap.parse_args()
    global REACH
    REACH = a.reach
    out = a.out or os.path.join(ROOT, 'scratch', 'boss', f'{a.stage}-{a.section:02d}-{a.players}p-{a.weapon}.json')
    run = argparse.Namespace(stage=a.stage, section=a.section, core_a=a.core, players=a.players, weapon=a.weapon,
                             rom_a=None, mortal=True)
    state = out + '.state'
    hold = a.core != 'trace'
    if hold:
        same.starting_state(run, state)
    else:
        g = bot.begin(a.stage, a.core, a.players, bot.weapon_choice(a.weapon), rom=a.rom, section=a.section)
        g.save(state)
        g.close()
    f = Fight(a.rom if not hold else None, state, a.players, a.core, hold)
    g = f.g
    movie = []
    plans = [Plan(''), Plan('')]
    began = time.time()
    first_look = look(g.ram)
    moved_on = 0
    outcome = 'the limit was reached'
    while len(movie) < a.limit:
        now = look(g.ram)
        if g.screen != PLAYING:
            outcome = 'the screen changed'; break
        dead = [i + 1 for i in range(a.players) if now['vit'][i] <= 0]
        if dead:
            outcome = f'player {dead[0]} ran out of vitality'; break
        if a.stage == 3 and a.section >= 4 and g.word(sections.BOARD) == 0x260:
            outcome = 'the room was cleared (the board came back)'; break
        if now['step'] != first_look['step'] and (a.until is None or now['step'] == a.until):
            moved_on += 1
            if moved_on > 12:                                            # a second and a half into what follows
                outcome = f'the stage moved on (step {first_look["step"]:02x} to {now["step"]:02x})'; break
        choices = SHIP_PLANS if now['kinds'][0] in SHIPS else FOOT_PLANS
        f.keep()
        plans = [p.after() for p in plans]
        for player in range(a.players):
            best, best_value = plans[player], None
            for candidate in choices:
                trial = list(plans); trial[player] = candidate
                value = score(now, f.ahead(trial), player)
                if best_value is None or value > best_value + 1e-9:
                    best, best_value = candidate, value
            plans[player] = best
        f.resume()
        first = len(movie)
        for i in range(DECIDE):
            movie.append((plans[0].buttons(i), plans[1].buttons(i) if a.players == 2 else ''))
        while f.frame() < first + DECIDE and g.screen == PLAYING:
            f.advance(*movie[min(f.frame(), len(movie) - 1)])
        if (first // DECIDE) % 30 == 0:
            now = look(g.ram)
            print(f'game frame {first:5} ({first / 60:5.1f} s): enemy vitality {now["enemy"]}, players {now["vit"][:a.players]}, '
                  f'at {[(x - 128, y - 128) for x, y in now["at"][:a.players]]}, plans {plans[:a.players]}, late {g.late}, '
                  f'{time.time() - began:.0f} s', flush=True)
    now = look(g.ram)
    print(f'ended at game frame {f.frame()}: {outcome}; enemy vitality {now["enemy"]}, players {now["vit"][:a.players]}, '
          f'video frames {g.video}, late {g.late}, held {f.held_frames}')
    json.dump({'stage': a.stage, 'section': a.section, 'core': a.core, 'rom': os.path.abspath(a.rom) if a.rom and not hold else None, 'hold': hold, 'players': a.players, 'weapon': a.weapon, 'outcome': outcome,
               'vitality': [first_look['vit'][:a.players], now['vit'][:a.players]],
               'enemy': [first_look['enemy'], now['enemy']],
               'buttons': movie[:f.frame() + 1]}, open(out, 'w'))
    f.close()


if __name__ == '__main__':
    main()
