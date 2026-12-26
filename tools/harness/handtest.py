#!/usr/bin/env python3
"""Save states for playing the patched ROM by hand, a section at a time, in RetroArch.

    tools/harness/handtest.py [--rom ROM] [--players 2] [--only SLOT ...]

Each state is made on RetroArch's own BlastEm core (so RetroArch can load it) by walking the
patched ROM from power-on to the start of a section, as sections.py does, with one player
holding flame and flame. They're written to scratch/play/states/ as RetroArch names a game's
state slots (NAME.state, NAME.state1 ... NAME.state9), with a copy of the ROM under that NAME
in scratch/play/, a cheat file that keeps player 1's vitality at 999, and a config to start
RetroArch with:

    retroarch -L ~/.config/retroarch/cores/blastem_libretro.so \\
        "scratch/play/Gunstar Heroes (USA) (improvement patch v1.1).md" \\
        --appendconfig scratch/play/retroarch.cfg

With --players 2 both players hold flame and flame, the game is named NAME (2P) so its
slots are its own, both players' vitality is held, and the config (retroarch-2p.cfg) gives
port 2 the same controller as port 1, so one person drives both players with one pad.

The walk keeps the player's vitality up and, when stuck, kills enemies early, so a section
may start a little emptier than it would in play. The fights themselves start fresh.
"""
import argparse
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLAY = os.path.join(ROOT, 'scratch', 'play')
NAME = 'Gunstar Heroes (USA) (improvement patch v1.1)'
CORE = os.path.expanduser('~/.config/retroarch/cores/blastem_libretro.so')
FLAME = 3

# Slot: (stage, section). Chosen for the fights that were slowest on the original and for
# what version 1.1 changed (the shooter, the boss rush, walking on foot).
SLOTS = {
    0: (0, 7),      # jungle: Pinky Roader
    1: (1, 6),      # mine: Seven Force
    2: (2, 0),      # airship: the climb, into the fight at the top
    3: (2, 7),      # airship: the helicopter
    4: (3, 4),      # dice palace: square 1, the golden snake
    5: (5, 0),      # space: the shooter's opening
    6: (5, 7),      # space: the shooter's boss
    7: (5, 9),      # space: the boss rush room
    8: (6, 4),      # final battle: the boss in the orange room
    9: (6, 7),      # final battle: the last boss
}

CHEAT = '''cheats = "{count}"
cheat0_desc = "Player 1 vitality 999"
cheat0_code = ""
cheat0_enable = "true"
cheat0_big_endian = "false"
cheat0_handler = "1"
cheat0_memory_search_size = "4"
cheat0_cheat_type = "1"
cheat0_value = "999"
cheat0_address = "42020"
cheat0_address_bit_position = "0"
cheat0_rumble_type = "0"
cheat0_rumble_value = "0"
cheat0_rumble_port = "0"
cheat0_rumble_primary_strength = "0"
cheat0_rumble_primary_duration = "0"
cheat0_rumble_secondary_strength = "0"
cheat0_rumble_secondary_duration = "0"
cheat0_repeat_count = "1"
cheat0_repeat_add_to_value = "0"
cheat0_repeat_add_to_address = "1"
'''


def cheats(players):
    text = CHEAT.replace('{count}', str(players))
    if players == 2:
        text += CHEAT.split('\n', 1)[1].replace('cheat0_', 'cheat1_').replace(
            'Player 1', 'Player 2').replace('"42020"', '"42532"')
    return text


def game_name(players):
    return NAME + (' (2P)' if players == 2 else '')


def slot_path(slot, players=1):
    return os.path.join(PLAY, 'states', game_name(players) + ('.state' if slot == 0 else f'.state{slot}'))


def make(slot, rom, players=1):
    import sections
    from gunstar import Gunstar
    stage, section = SLOTS[slot]
    step, after_checkpoint, what = sections.SECTIONS[stage][section]
    g = Gunstar(rom=rom, core=CORE, pad2=players == 2)
    # Walked on the patched ROM itself, from power-on, so the Z80 has the sample fix loaded.
    g.start(stage, FLAME, players, checkpoint=after_checkpoint)
    walk = sections.Walk(g)
    walk.square = step[1] if isinstance(step, tuple) else None
    if not sections.reached(g, walk, step):
        if not walk.until(lambda gg: sections.reached(gg, walk, step)):
            raise RuntimeError(f'never reached stage {stage} section {section}')
    for record in (0xA400, 0xA600)[:players]:   # both slots flame, both in use
        for address in (0x6E, 0x70):
            g.poke(record + address, 0)
            g.poke(record + address + 1, 4 * FLAME + 4)
        g.poke(record + 0x72, 3)
        g.poke(record + 0x81, g.byte(record + 0x81) | 1)    # redraw the weapon icons
        g.poke(record + 0x24, 999 >> 8)
        g.poke(record + 0x25, 999 & 0xFF)
    g.step(2)
    g.save(slot_path(slot, players))
    g.shot(os.path.join(PLAY, f'slot{slot}-{players}p.png'))
    g.close()
    return f'slot {slot}: {stage}-{section} {what}'


def pad1_index():
    """Which controller RetroArch gives port 1, from its own config."""
    with open(os.path.expanduser('~/.config/retroarch/retroarch.cfg')) as f:
        for line in f:
            if line.startswith('input_player1_joypad_index'):
                return line.split('"')[1]
    return '0'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom', default=os.path.join(ROOT, 'build', 'gunstar-patched.md'))
    ap.add_argument('--players', type=int, default=1, choices=(1, 2))
    ap.add_argument('--only', type=int, nargs='*')
    a = ap.parse_args()
    name = game_name(a.players)
    os.makedirs(os.path.join(PLAY, 'states'), exist_ok=True)
    os.makedirs(os.path.join(PLAY, 'cheats', 'BlastEm'), exist_ok=True)
    shutil.copyfile(a.rom, os.path.join(PLAY, name + '.md'))
    with open(os.path.join(PLAY, 'cheats', 'BlastEm', name + '.cht'), 'w') as f:
        f.write(cheats(a.players))
    config = 'retroarch.cfg' if a.players == 1 else 'retroarch-2p.cfg'
    with open(os.path.join(PLAY, config), 'w') as f:
        f.write(f'savestate_directory = "{os.path.join(PLAY, "states")}"\n'
                f'savefile_directory = "{os.path.join(PLAY, "saves")}"\n'
                'sort_savestates_enable = "false"\n'
                'sort_savestates_by_content_enable = "false"\n'
                'savestates_in_content_dir = "false"\n'
                'savestate_auto_load = "false"\n'
                'savestate_auto_save = "false"\n'
                f'cheat_database_path = "{os.path.join(PLAY, "cheats")}"\n'
                'apply_cheats_after_load = "true"\n')
        if a.players == 2:
            f.write(f'input_player2_joypad_index = "{pad1_index()}"\n')
    slots = a.only if a.only is not None else sorted(SLOTS)
    rom = os.path.abspath(a.rom)
    with ProcessPoolExecutor(max_workers=5) as pool:
        for line in pool.map(make, slots, [rom] * len(slots), [a.players] * len(slots)):
            print(line, flush=True)


if __name__ == '__main__':
    main()
