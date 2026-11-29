#!/usr/bin/env python3
"""Play the game from a script that can see what the game is doing.

    from play import Game
    g = Game()                          # the original ROM; Game(rom) for another
    g.step(5, 'RIGHT+B')                # five frames with those buttons held
    g.word(0xA280)                      # a word of the 68000's RAM (FFA280)
    g.keep(1); ...; g.back(1)           # remember the machine's state, and return to it
    g.shot('scratch/x.png')

The game runs on BlastEm's libretro core inside build/runner, in its command mode (-I).
After every step the 68000's whole RAM is here to read, so a script can decide each press
from where things are, not from a frame count.

`docs/how-the-game-works.md` has what's known about the game's memory.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import romcheck

RUNNER = os.path.join(ROOT, 'build', 'runner')
BLASTEM = os.path.join(ROOT, 'build', 'cores', 'blastem', 'blastem_libretro.so')
CORE = os.environ.get('PLAY_CORE') or BLASTEM


def original():
    return romcheck.find_rom()


class Game:
    def __init__(self, rom=None, core=None, pad2=False, audio=None):
        """audio names a file to take the core's sound: 16-bit stereo samples, as they come."""
        core = core or CORE
        command = [RUNNER, core, rom or original(), '-q']
        if audio:
            command += ['-a', audio]
        if 'blastem' in os.path.basename(core) or 'blastem' in core:
            command += ['-b', '0,8,11']     # BlastEm's core lays A, B and C out its own way
        command += ['-I']
        self.rom = rom or original()
        self.runner = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL)
        self.frame = 0
        self.kept = {}
        self.ram = bytes(0x10000)

    # --- the machine ---

    def _send(self, text):
        self.runner.stdin.write(text.encode() + b'\n')
        self.runner.stdin.flush()

    def _answer(self, text):
        self._send(text)
        answer = self.runner.stdout.readline().strip()
        if answer != b'ok':
            raise RuntimeError(f'{text}: {answer[:40]!r}')

    def step(self, frames=1, buttons=''):
        """Run frames with pad 1 holding buttons, such as 'UP+RIGHT' or 'B'. Reads RAM after."""
        self._send(f'step {frames} {buttons or "-"}')
        ram = self.runner.stdout.read(0x10000)
        if len(ram) != 0x10000:
            raise RuntimeError('the runner has gone')
        self.ram = ram
        self.frame += frames
        return self

    def step2(self, frames=1, buttons='', buttons2=''):
        """As step, with pad 2 holding buttons2."""
        self._send(f'step2 {frames} {buttons or "-"} {buttons2 or "-"}')
        ram = self.runner.stdout.read(0x10000)
        if len(ram) != 0x10000:
            raise RuntimeError('the runner has gone')
        self.ram = ram
        self.frame += frames
        return self

    def hits(self, *addresses):
        """(executions, cycles) so far for each address, on the profiling core."""
        self._send('hits ' + ' '.join(f'{a:x}' for a in addresses))
        numbers = list(map(int, self.runner.stdout.readline().split()))
        return list(zip(numbers[::2], numbers[1::2]))

    def poke(self, address, value):
        """Set a byte of RAM, address as FFxxxx or just xxxx."""
        self._answer(f'poke {address & 0xFFFF | 0xFF0000:x} {value & 0xFF:x}')
        self._send('ram')
        self.ram = self.runner.stdout.read(0x10000)

    def vdp(self):
        """Video memory (64K), the palette (64 words) and the vertical scroll values (64 words).

        BlastEm's core only; any other gives zeros.
        """
        self._send('video')
        data = self.runner.stdout.read(0x10100)
        if len(data) != 0x10100:
            raise RuntimeError('the runner has gone')
        return data[:0x10000], data[0x10000:0x10080], data[0x10080:]

    def section(self, number):
        """One section of BlastEm's saved state, as bytes: 4 is the YM2612, 5 the PSG."""
        self._send(f'section {number}')
        length = int.from_bytes(self.runner.stdout.read(4), 'big')
        return self.runner.stdout.read(length) if length else b''

    def sound(self):
        """What the sound chips have been told, without anything that depends on timing.

        From BlastEm's state: the YM2612's registers (but not 2A and 2B, the sample
        channel, which the Z80 writes), each channel's latched frequency and key state,
        and the PSG's tones, volumes and noise setting.
        """
        ym, psg = self.section(4), self.section(5)
        if len(ym) < 581 or len(psg) < 25:
            return b''
        registers = bytearray(ym[:287])                 # 21-B7 of each half
        registers[0x2A - 0x21] = registers[0x2B - 0x21] = 0
        channels = b''.join(ym[527 + 8 * c + 4:527 + 8 * c + 8] for c in range(6)) + ym[575:581]
        return bytes(registers) + channels + psg[2:10] + psg[18:22] + psg[23:25]

    def keep(self, slot=0):
        self._answer(f'keep {slot}')
        self.kept[slot] = self.frame

    def back(self, slot=0):
        self._answer(f'back {slot}')
        self.frame = self.kept[slot]
        self._send('ram')
        self.ram = self.runner.stdout.read(0x10000)

    def save(self, path):
        self._answer(f'save {os.path.abspath(path)}')

    def load(self, path):
        self._answer(f'load {os.path.abspath(path)}')
        self._send('ram')
        self.ram = self.runner.stdout.read(0x10000)

    def shot(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._answer(f'shot {os.path.abspath(path)}')

    def close(self):
        if self.runner.poll() is None:
            self._send('quit')
            self.runner.wait(timeout=10)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # --- reading RAM ---

    def byte(self, address):
        return self.ram[address & 0xFFFF]

    def word(self, address):
        return int.from_bytes(self.ram[address & 0xFFFF:][:2], 'big')

    def long(self, address):
        return int.from_bytes(self.ram[address & 0xFFFF:][:4], 'big')

    def bytes(self, address, count):
        return self.ram[address & 0xFFFF:][:count]

    # --- playing ---

    def press(self, buttons, hold=6, after=6):
        """A press and a release."""
        self.step(hold, buttons)
        return self.step(after)

    def until(self, test, buttons='', limit=3000, every=1):
        """Step until test(self) is true. Returns the frames it took, or raises."""
        start = self.frame
        while not test(self):
            if self.frame - start >= limit:
                raise TimeoutError(f'still waiting after {limit} frames, at frame {self.frame}')
            self.step(every, buttons)
        return self.frame - start
