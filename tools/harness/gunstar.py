#!/usr/bin/env python3
"""Things every script that plays Gunstar Heroes needs: getting into a stage, and
counting the frames the game ran late.

    from gunstar import Gunstar
    g = Gunstar()
    g.start(stage=0)            # stage 0 to 3, as the stage select lists them left to right
    g.step(60, 'RIGHT+B')
    g.late                      # frames since start() in which the game didn't finish its work

The game does a frame's work inside its vertical blank interrupt. FFA280 counts the frames
it finished, so video frames minus that count is the number it ran late. FFA284 is the
screen the game is on (docs/how-the-game-works.md lists them).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from play import Game

FRAMES_DONE = 0xA280
SCREEN = 0xA284
TITLE, WEAPONS, STAGES, PLAYING = 0x08, 0x20, 0x28, 0x38


class Gunstar(Game):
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

    def start(self, stage=0, weapon=0, players=1, fixed=False, weapon2=None, limit=4000):
        """From power-on to the first frame of a stage.

        weapon is 0 to 3 as the weapon screen lists them: force, lightning, chaser, flame.
        fixed chooses "fixed shot". With two players, weapon2 is the second player's
        (the same as the first's unless given), chosen on pad 2.
        """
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
        for _ in range(stage):
            self.press('RIGHT', 4, 20)
        while self.screen != PLAYING:
            self.press('START', 4, 26)
        self.video = self.finished = 0
        return self
