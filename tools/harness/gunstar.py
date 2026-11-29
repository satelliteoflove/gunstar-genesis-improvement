#!/usr/bin/env python3
"""Things every script that plays Gunstar Heroes needs: getting into a stage, and
counting the frames the game ran late.

    from gunstar import Gunstar
    g = Gunstar()
    g.start(stage=0)            # stage 0 to 3, as the stage select lists them left to right; 4 to 6 after
    g.start(stage=2, section=3) # a later stretch of a stage (sections.py lists them)
    g.step(60, 'RIGHT+B')
    g.late                      # frames since start() in which the game didn't finish its work

The game does a frame's work inside its vertical blank interrupt. FFA280 counts the frames
it finished, so video frames minus that count is the number it ran late. FFA284 is the
screen the game is on (docs/how-the-game-works.md lists them).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import play
from play import Game

FRAMES_DONE = 0xA280
SCREEN = 0xA284
TITLE, WEAPONS, STAGES, LOADING, PLAYING = 0x08, 0x20, 0x28, 0x34, 0x38
STAGE = 0xA204                  # the stage number times 4: 0 to 12 for the four on the stage select, 16 to 24 after
STAGES_DONE = 0xA208            # one bit for each of the first four stages finished
CHECKPOINT = 0xA212             # a word for each stage, 4 if it's to start at its checkpoint
CORE_NAMES = {'blastem_libretro.so': 'blastem', 'picodrive_trace_libretro.so': 'trace',
              'picodrive_libretro.so': 'picodrive', 'libblastem.so': 'cov',
              'genesis_plus_gx_libretro.so': 'gpgx'}


class Gunstar(Game):
    def __init__(self, rom=None, core=None, pad2=False, audio=None):
        Game.__init__(self, rom, core, pad2, audio)
        path = core or play.CORE
        self.core_path = path
        self.core_name = CORE_NAMES.get(os.path.basename(path), os.path.basename(path))

    def load(self, path):
        """As Game.load. A core that hasn't run a frame yet resets the machine on its first
        frame, which would undo the load, so run one first."""
        if self.frame == 0:
            Game.step(self, 1)
        Game.load(self, path)
        return self

    screen = property(lambda self: self.word(SCREEN))
    done = property(lambda self: self.word(FRAMES_DONE))

    def step(self, frames=1, buttons=''):
        """As Game.step, one frame at a time so that late frames can be counted.

        The count is video frames less finished frames, kept as a running total. Some
        emulators end their frame right where the game counts one, so the count can go
        up twice in one frame and not at all in the next without anything being late.
        """
        for _ in range(frames):
            before = self.done
            Game.step(self, 1, buttons)
            self.video = getattr(self, 'video', 0) + 1
            self.finished = getattr(self, 'finished', 0) + ((self.done - before) & 0xFFFF)
        return self

    late = property(lambda self: getattr(self, 'video', 0) - getattr(self, 'finished', 0))

    def both(self, frames, buttons='', buttons2=''):
        """As step, with pad 2 as well, counting late frames the same way."""
        for _ in range(frames):
            before = self.done
            Game.step2(self, 1, buttons, buttons2)
            self.video = getattr(self, 'video', 0) + 1
            self.finished = getattr(self, 'finished', 0) + ((self.done - before) & 0xFFFF)
        return self

    def start(self, stage=0, weapon=0, players=1, fixed=False, weapon2=None, limit=4000,
              section=0, checkpoint=False, log=None):
        """From power-on to the first frame of a stage, or of a section of one.

        weapon is 0 to 3 as the weapon screen lists them: force, lightning, chaser, flame.
        fixed chooses "fixed shot". With two players, weapon2 is the second player's
        (the same as the first's unless given), chosen on pad 2.

        section is one of the stretches sections.py lists for the stage. Getting there means
        playing with cheats, so the first time it's asked for on a core with a set of players
        and weapons, the machine is saved in scratch/states/ and later calls load that (only
        for the original ROM). checkpoint starts the stage where it starts again after a
        continue. log is called with a line of text at each step of the walk.
        """
        self.players = players
        if section:
            return self._section(stage, section, weapon, players, fixed, weapon2, limit, log)
        self.step(700)                          # the logos; Start then skips the story
        while self.screen != TITLE:
            self.press('START', 4, 56)
            if self.frame > limit:
                raise TimeoutError('never reached the title')
        self.step(120)
        self.press('START', 4, 40)              # "press start" becomes the menu
        if players == 2:
            self.press('DOWN', 4, 30)
        while self.screen != WEAPONS:
            self.press('START', 4, 26)
        self.step(150)
        # Each player: shot type, then weapon, then END, with C to confirm each. The
        # screen moves on by itself once every player has confirmed, so stop pressing then.
        for pad, choice in ((1, weapon), (2, weapon if weapon2 is None else weapon2))[:players]:
            def press(buttons):
                if self.screen != WEAPONS:
                    return
                if pad == 1:
                    self.both(4, buttons, '')
                else:
                    self.both(4, '', buttons)
                self.both(36)
            if fixed:
                press('RIGHT')
            press('C')
            for _ in range(choice):
                press('RIGHT')
            press('C')
            press('C')
        while self.screen != STAGES:
            self.step(10)
            if self.frame > limit * 2:
                raise TimeoutError('never reached the stage select')
        self.step(90)
        for _ in range(stage if stage < 4 else 0):
            self.press('RIGHT', 4, 20)
        while self.screen not in (LOADING, PLAYING):
            self.step(1, 'START' if self.frame % 30 < 4 else '')
        if stage >= 4 or checkpoint:
            # Stages 5 to 7 aren't on the stage select. The loading screen reads the stage
            # (FFA204, the stage number times 4) on its second frame, so change it on the first.
            # The stage's checkpoint word is read on the same frame.
            if self.screen != LOADING or self.word(SCREEN + 2) != 0:
                raise RuntimeError('missed the loading screen')
            if stage >= 4:
                self.poke(STAGE + 1, stage * 4)
                self.poke(STAGES_DONE, 0x0F)
            if checkpoint:
                self.poke(CHECKPOINT + 2 * stage + 1, 4)
        while self.screen != PLAYING:
            self.step(1)
        self.video = self.finished = 0
        return self

    def _rested(self, path):
        """A copy of a state saved with the original ROM that another ROM can load.

        A section's state can be from the middle of a frame's work or of a load, with the
        68000 inside code that a patch has replaced. So the original is run on from it to
        a moment between frames with the loader idle, when the 68000 is in the idle loop,
        which no patch moves, and that is saved. Only BlastEm's core ends its frames at
        such a moment, so on the others a ROM that isn't the original walks to the section
        itself, every time.
        """
        other = Gunstar(core=self.core_path, pad2=True)
        other.load(path)
        rested = path + f'.rest{os.getpid()}'
        for _ in range(900):
            Game.step(other, 1)
            idle = other.word(0xF720) == 0
            if idle and other.byte(0xF704) == 1:
                break
        else:
            other.close()
            raise RuntimeError('the game never came to rest')
        other.save(rested)
        other.close()
        self.load(rested)
        os.remove(rested)
        return rested

    def _section(self, stage, section, weapon, players, fixed, weapon2, limit, log):
        import sections
        step, after_checkpoint, _ = sections.SECTIONS[stage][section]
        path = sections.state_path(self.core_name, stage, section, players, weapon, weapon2, fixed)
        original = os.path.abspath(self.rom) == os.path.abspath(play.original())
        if original and os.path.exists(path):
            self.load(path)
        elif os.path.exists(path) and self.core_name == 'blastem':
            self._rested(path)
        else:
            self.start(stage, weapon, players, fixed, weapon2, limit, checkpoint=after_checkpoint)
            walk = sections.Walk(self, log=log)
            walk.square = step[1] if isinstance(step, tuple) else None
            if not sections.reached(self, walk, step):
                if not walk.until(lambda g: sections.reached(g, walk, step)):
                    raise RuntimeError(f'never reached stage {stage} section {section}')
            if original:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                self.save(path)
        self.video = self.finished = 0
        return self
