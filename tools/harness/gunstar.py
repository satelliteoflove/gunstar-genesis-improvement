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

    def start(self, stage=0, limit=4000):
        """From power-on to the first frame of a stage, one player, the default weapons."""
        self.step(700)                          # the logos; Start then skips the story
        while self.screen != TITLE:
            self.press('START', 4, 56)
            if self.frame > limit:
                raise TimeoutError('never reached the title')
        self.step(120)
        while self.screen != STAGES:
            self.press('START', 4, 26)
            if self.frame > limit * 2:
                raise TimeoutError('never reached the stage select')
        self.step(90)
        for _ in range(stage):
            self.press('RIGHT', 4, 20)
        while self.screen != PLAYING:
            self.press('START', 4, 26)
        self.video = self.finished = 0
        return self
