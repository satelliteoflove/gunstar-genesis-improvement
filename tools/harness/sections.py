#!/usr/bin/env python3
"""Getting to any section of any stage, by playing there with cheats.

    tools/harness/sections.py                       # list the sections
    tools/harness/sections.py STAGE [--core NAME] [--players 2] [--weapon NAME] [--weapon2 NAME]
                              [--all | --section N] [--sheet FILE]

Each stage's script (the routine for the stage under 00391C) keeps its place in FFA950, which
goes up in steps of 4 as the stage goes on: a step waits for the camera to reach a point, or
for a fight to end, then sets up the next. A section here is a stretch of a stage that starts
at a given value of FFA950, the first time the script reaches it. docs/notes/stages.md has the
list with what each one is.

There's no way to start the script at a later step and have the stage make sense (the camera,
the enemies already released and the graphics loaded all depend on what came before), so
reaching a section means playing to it. The one exception is each stage's checkpoint, the place
a stage starts again after a continue: the word FFA212 + 2 x stage set to 4 on the loading
screen starts the stage there, and sections after the checkpoint are played to from it.

The walk keeps every player's vitality topped up, and runs right firing, jumping every 24
frames. With two players, player 2 is kept where player 1 is, since otherwise one player stuck
on a ledge holds the camera, and so the other, back. If the script hasn't moved on for a few
seconds it sets the vitality of every enemy (collision role A5, bit 5 of byte $21) to -1, and
if the camera stops moving it tries other moves for a while (dropping down, jumping left). That's enough to get through every stage,
although it kills things early, so the scene at the start of a section may be lighter than an
ordinary player would see it. Bosses that keep their vitality outside role A5 (the final boss
keeps it in a record of kind 010) get theirs cut to 10 instead, when it's 1,000 or more.

The dice palace (stage 3) is a board game after its checkpoint: the script sits at step 18
while a controller in record C980 (kind 260) moves a token around 19 squares, and each square
is a room. Its sections are rooms, named by square. The walk throws the die for the player:
when the controller waits for a throw (its word 4 is 0C) it writes the result to 8044 as the
die would (bit 7 set, the number of squares less one, times two, in 8045), with the thrower's
token (DE80) in 8046 and the thrower (A400) in 80D8, choosing a number that lands on the next
square wanted and never on an item square or "the way back". A room has begun when C980 holds
another kind.

States are saved as scratch/states/CORE/STAGE-SECTION-PLAYERS-WEAPONS.state, for example
scratch/states/blastem/2-03-2p-flame.state. A state only loads on the core that saved it, so
each core has its own. Gunstar.start(stage, section=N) uses the state if it's there and makes
it if it isn't; --all makes every section's state for one stage in one walk.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATES = os.path.join(ROOT, 'scratch', 'states')
STEP = 0xA950                   # the stage script's place, in steps of 4
CHECKPOINT = 0xA212             # a word for each stage: 4 starts the stage at its checkpoint
CAMERA_X, CAMERA_Y = 0xA900, 0xA904
PLAYING, CLEARED = 0x38, 0x40
WEAPON_NAMES = ['force', 'lightning', 'chaser', 'flame']

# For each stage: (where the section starts, whether it's played to from the checkpoint, what
# it is). Where it starts is a step of the stage script (FFA950), or ('square', N) for a room
# of the dice palace's board. Section 0 is always the stage's own start.
SECTIONS = {
    0: [(0x00, False, 'jungle: the opening run'),
        (0x0C, False, 'jungle: Papaya Dance, the mid-boss'),
        (0x10, False, 'jungle: the run to the tree house'),
        (0x14, False, 'jungle: the tree house'),
        (0x1C, False, 'jungle: the pyramid climb'),
        (0x30, True, 'jungle: the checkpoint, over the pyramid'),
        (0x48, True, 'jungle: the forest'),
        (0x58, True, 'jungle: Pinky Roader, the boss')],
    1: [(0x00, False, 'mine: the opening ride'),
        (0x18, False, 'mine: the first tunnel'),
        (0x1C, False, 'mine: the tunnel with the mine train'),
        (0x2C, False, 'mine: the shaft'),
        (0x40, False, 'mine: the lower tunnel'),
        (0x44, False, 'mine: the long train'),
        (0x4C, True, 'mine: Seven Force, the boss')],
    2: [(0x00, False, 'airship: the climb'),
        (0x08, False, 'airship: the fight at the top of the climb'),
        (0x10, False, 'airship: the deck'),
        (0x20, False, 'airship: the gunship, a mid-boss'),
        (0x28, True, 'airship: the checkpoint, on the wing'),
        (0x2C, True, 'airship: the wing, a mid-boss'),
        (0x34, True, 'airship: the run to the boss'),
        (0x38, True, 'airship: the helicopter, the boss')],
    3: [(0x00, False, 'dice palace: the entrance'),
        (0x08, False, 'dice palace: the soldier waves'),
        (0x0C, False, 'dice palace: the last wave before the board'),
        (0x18, True, 'dice palace: the board')] +
       [(('square', n), True, f'dice palace: square {n}, {room}') for n, room in (
           (1, 'the golden snake'), (3, 'the green rocket'), (4, 'the timed maze of pipes'),
           (5, 'the little robot in the gold room'), (6, 'the face'), (7, 'the tank'),
           (8, 'the smiling balls'), (9, 'the timed maze with soldiers'), (11, 'the green frog'),
           (12, 'the room of pipes over lava'), (13, 'the mud man, where fire is forbidden'),
           (14, 'the cocoon'), (15, 'the danger room'), (18, 'the boss'))],
    4: [(0x00, False, "Empire's base: the opening"),
        (0x08, False, "Empire's base: the first wave"),
        (0x14, False, "Empire's base: the second wave"),
        (0x20, False, "Empire's base: the third wave"),
        (0x28, False, "Empire's base: the run to the checkpoint"),
        (0x30, False, "Empire's base: the walking machine"),
        (0x34, False, "Empire's base: the boss")],
    5: [(0x00, False, 'space: the shooter opening'),
        (0x08, False, 'space: Timeron, the mid-boss'),
        (0x0C, False, 'space: the shooter after Timeron'),
        (0x14, False, 'space: under the big ship'),
        (0x1C, False, 'space: the hangars'),
        (0x24, False, 'space: the run to the battleship'),
        (0x28, False, 'space: the battleship'),
        (0x30, False, "space: the shooter's boss"),
        (0x34, True, 'space: the checkpoint, on foot inside'),
        (0x3C, True, 'space: the boss rush room')],
    6: [(0x00, False, 'final battle: the opening corridor'),
        (0x08, False, 'final battle: the pipes'),
        (0x14, False, 'final battle: the boss at the window'),
        (0x1C, False, 'final battle: the run along the hull'),
        (0x24, False, 'final battle: the boss in the orange room'),
        (0x30, False, 'final battle: the boss on the ledge'),
        (0x38, False, 'final battle: the fight in the blue room'),
        (0x44, True, 'final battle: the last boss')],
}

DICE_STAGE = 3
BOARD, BOARD_STEP = 0xC980, 0x18        # the board's controller, kind 260, and the script's step
BOARD_SQUARES = (0x9800, 19)            # a word for each square; the low five bits are its kind
SKIP = (2, 10, 16, 17)                  # item squares and "the way back"


def reached(g, walk, where):
    """Whether the section that starts at where has begun."""
    if isinstance(where, tuple):
        return (g.word(STEP) == BOARD_STEP and g.word(BOARD) not in (0, 0x260)
                and walk is not None and walk.landed == where[1])
    return g.word(STEP) == where


def state_path(core, stage, section, players=1, weapon=0, weapon2=None, fixed=False):
    weapons = WEAPON_NAMES[weapon]
    if players == 2 and weapon2 is not None and weapon2 != weapon:
        weapons += '-' + WEAPON_NAMES[weapon2]
    if fixed:
        weapons += '-fixed'
    return os.path.join(STATES, core, f'{stage}-{section:02d}-{players}p-{weapons}.state')


class Walk:
    """Plays a stage from where it is with cheats, calling back at each new script step."""

    def __init__(self, g, stuck=6, log=None):
        self.g = g
        self.stuck = stuck
        self.log = log
        self.frame = 0
        self.since_step = 0
        self.since_move = 0
        self.last_step = None
        self.last_camera = None
        self.recovery, self.recovery_until = -1, 0
        self.square = None              # the dice palace square wanted, if any
        self.landed = None              # the square the last forced throw was for

    def kill(self):
        """Every enemy that can be hurt (role A5) with vitality left gets -1."""
        g, killed = self.g, []
        for record in [0xA800] + list(range(0xC800, 0xE000, 0x60)):
            vitality = g.word(record + 0x24)
            if not g.word(record) or not 0 < vitality < 0x8000:
                continue
            if g.byte(record + 0x21) & 0x20:
                killed.append(f'{record:x}:{g.word(record):x}:{vitality}')
                g.poke(record + 0x24, 0xFF)
                g.poke(record + 0x25, 0xFF)
            elif vitality >= 1000:
                killed.append(f'{record:x}:{g.word(record):x}:{vitality}>10')
                g.poke(record + 0x24, 0)
                g.poke(record + 0x25, 10)
        return killed

    def throw(self):
        """On the dice palace's board, throw the die for the player when it's wanted."""
        g = self.g
        if (g.word(0xA204) != DICE_STAGE * 4 or g.word(STEP) != BOARD_STEP or g.word(BOARD) != 0x260
                or g.word(BOARD + 4) != 0x0C or g.byte(0x8044) & 0x80):
            return
        at = g.word(0xDE80 + 0x48) // 2
        squares = [n for n in range(at + 1, min(at + 6, 18) + 1) if n not in SKIP]
        short = [n for n in squares if self.square is not None and n < self.square]
        if self.square in squares:
            to = self.square
        elif short:
            to = short[-1]
        else:
            to = squares[0]
        g.poke(0x8045, 2 * (to - at - 1))
        g.poke(0x8044, 0x80)
        g.poke(0x8046, 0xDE)
        g.poke(0x8047, 0x80)
        g.poke(0x80D8, 0xA4)
        g.poke(0x80D9, 0x00)
        self.landed = to
        if self.log:
            self.log(f'frame {self.frame}: threw the die from square {at} to {to}')

    def buttons(self):
        f = self.frame
        fire = '+B' if f % 32 < 28 else ''
        jump = '+C' if f % 24 < 8 else ''
        if self.since_move >= 240 and f >= self.recovery_until:
            # The camera hasn't moved for 4 seconds: try something else for 6 seconds.
            self.recovery = (self.recovery + 1) % 4
            self.recovery_until = f + 360
            self.since_move = 0
        if f < self.recovery_until:
            t = f - (self.recovery_until - 360)
            if self.recovery == 0:              # drop through the floor twice, then walk
                return 'DOWN+C' if t < 8 or 40 <= t < 48 else 'RIGHT' + fire
            if self.recovery == 1:
                return 'RIGHT' + fire
            if self.recovery == 2:
                return ('LEFT' if t < 120 else 'RIGHT') + fire + jump
            return 'RIGHT+UP' + fire + ('+C' if f % 40 < 20 else '')
        return 'RIGHT' + fire + jump

    def frame_of_play(self):
        g = self.g
        self.throw()
        if g.screen != PLAYING:
            b = 'START' if self.frame % 30 < 4 else ''
            g.both(1, b, b)
        else:
            b = self.buttons()
            g.both(1, b, b if getattr(g, 'players', 1) == 2 else '')
        self.frame += 1
        step, camera = g.word(STEP), (g.long(CAMERA_X) >> 16, g.long(CAMERA_Y) >> 16)
        self.since_step = 0 if step != self.last_step else self.since_step + 1
        self.since_move = 0 if camera != self.last_camera or step != self.last_step else self.since_move + 1
        new = step != self.last_step
        self.last_step, self.last_camera = step, camera
        if g.screen == PLAYING:
            if getattr(g, 'players', 1) == 2:
                # The camera keeps both players in view, so a stuck player 2 holds player 1
                # back: keep player 2 where player 1 is.
                for i in range(8):
                    g.poke(0xA610 + i, g.byte(0xA410 + i))
            if self.frame % 60 == 0:
                g.poke(0xA425, 100)
                if getattr(g, 'players', 1) == 2:
                    g.poke(0xA625, 100)
            if self.since_step and self.since_step % (self.stuck * 60) == 0:
                killed = self.kill()
                if self.log and killed:
                    self.log(f'  frame {self.frame}: killed {" ".join(killed)}')
        return new

    def until(self, test, limit=60000):
        """Walk until test(g) is true, after a new step. Returns False if it gave up."""
        g = self.g
        for _ in range(limit):
            new = self.frame_of_play()
            if self.log and new:
                self.log(f'frame {self.frame}: step {g.word(STEP):x} camera {self.last_camera[0]:x},'
                         f'{self.last_camera[1]:x} A800 {g.word(0xA800):x}')
            if test(g):
                return True
            if g.screen == CLEARED:
                return False
        return False


def make_all(stage, core='blastem', players=1, weapon=0, weapon2=None, fixed=False, sheet=None, log=print):
    """Save every section's state for one stage: one walk from the stage's start for the
    sections before its checkpoint, and one from the checkpoint for the rest. Returns the
    screenshots taken at each section's start."""
    import bot
    from gunstar import Gunstar
    shots = []
    for after in (False, True):
        wanted = [(n, s) for n, (s, a, _) in enumerate(SECTIONS[stage]) if a == after]
        if not wanted:
            continue
        g = Gunstar(core=bot.CORES[core])
        g.start(stage, weapon, players, fixed, weapon2, checkpoint=after)
        walk = Walk(g, log=log)
        for n, step in wanted:
            walk.square = step[1] if isinstance(step, tuple) else None
            if not reached(g, walk, step) and not walk.until(lambda g: reached(g, walk, step)):
                log(f'stage {stage}: never reached section {n} ({step})')
                break
            path = state_path(g.core_name, stage, n, players, weapon, weapon2, fixed)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            g.save(path)
            log(f'stage {stage} section {n}: saved {os.path.relpath(path, ROOT)} at frame {walk.frame}')
            if sheet:                   # a second in, since a stage's first frames are black
                shot = f'{sheet}.{n:02d}.png'
                g.keep(9)
                g.step(60)
                g.shot(shot)
                g.back(9)
                shots.append((f'{stage}-{n:02d} {SECTIONS[stage][n][2]}', shot))
        g.close()
    if sheet and shots:
        contact_sheet(sheet, shots)
    return shots


def contact_sheet(path, shots, columns=4):
    """shots is a list of (label, png); the pngs are removed once they're on the sheet."""
    from PIL import Image, ImageDraw
    pictures = [Image.open(p).convert('RGB').resize((320, 224)) for _, p in shots]
    page = Image.new('RGB', (320 * columns, 224 * ((len(pictures) + columns - 1) // columns)))
    draw = ImageDraw.Draw(page)
    for i, (picture, (label, shot)) in enumerate(zip(pictures, shots)):
        x, y = (i % columns) * 320, (i // columns) * 224
        page.paste(picture, (x, y))
        draw.rectangle((x, y, x + 6 * len(label) + 4, y + 11), fill=(0, 0, 0))
        draw.text((x + 2, y), label, fill=(255, 255, 0))
        os.remove(shot)
    page.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stage', type=int, nargs='?')
    ap.add_argument('--core', default='blastem')
    ap.add_argument('--players', type=int, default=1, choices=(1, 2))
    ap.add_argument('--weapon', default='force', choices=WEAPON_NAMES)
    ap.add_argument('--weapon2', choices=WEAPON_NAMES)
    ap.add_argument('--all', action='store_true', help="save every section's state")
    ap.add_argument('--section', type=int, help="save one section's state")
    ap.add_argument('--sheet', help='a contact sheet of the sections reached (scratch/ only)')
    a = ap.parse_args()
    if a.stage is None:
        for stage, sections in SECTIONS.items():
            for n, (step, after, name) in enumerate(sections):
                where = f'square {step[1]:2}' if isinstance(step, tuple) else f'step {step:02x}  '
                print(f'{stage} {n:2}  {where}{"  from the checkpoint" if after else "                     "}  {name}')
        return
    weapon = WEAPON_NAMES.index(a.weapon)
    weapon2 = WEAPON_NAMES.index(a.weapon2) if a.weapon2 else None
    if a.all:
        make_all(a.stage, a.core, a.players, weapon, weapon2, sheet=a.sheet)
    elif a.section is not None:
        import bot
        from gunstar import Gunstar
        g = Gunstar(core=bot.CORES[a.core])
        g.start(a.stage, weapon, a.players, weapon2=weapon2, section=a.section, log=print)
        if a.sheet:
            g.shot(a.sheet)
        g.close()


if __name__ == '__main__':
    main()
