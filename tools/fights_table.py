#!/usr/bin/env python3
"""fights_table.py: write docs/fights.md from the fights' results (tools/harness/fights.py).

Reads docs/data/fights-flame+flame-v1.0.json (the patch's first version, changes 1 to 13) and
docs/data/fights-flame+flame-v1.1.json (version 1.1, all twenty-two); both hold the original's figures too.
fights.py writes them: --rom ROM --tag v1.1.
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'harness'))
import sections

FPS = 59.9227


def load(tag):
    rows = json.load(open(os.path.join(ROOT, 'docs', 'data', f'fights-flame+flame-{tag}.json')))
    return {(r['fight'], r['players']): r for r in rows}


def share(r):
    return 100 * r['late'] / max(1, r['video'] - r['held'])


def ended(row):
    text = row['outcome']
    if 'limit' in text:
        return 'not over after two minutes'
    return 'won'


def table(old, new, players, out):
    out.append('| Fight | Game time | Original | Version 1.0 | Version 1.1 | Ended |')
    out.append('|---|---|---|---|---|---|')
    totals = [[0, 0], [0, 0], [0, 0]]
    for key in sorted((k for k in old if k[1] == players), key=lambda k: [int(x) for x in k[0].split('-')]):
        a, b = old[key], new[key]
        stage, section = map(int, key[0].split('-'))
        runs = (a['original'], a['patched'], b['patched'])
        for total, r in zip(totals, runs):
            total[0] += r['late']; total[1] += r['video'] - r['held']
        cells = [f'{r["late"]:,} ({share(r):.1f}%)' for r in runs]
        same = '' if a['differs_from'] is None and b['differs_from'] is None else ' **(differs)**'
        out.append(f'| {sections.SECTIONS[stage][section][-1]} | {a["game_frames"] / 60:.0f} s | ' + ' | '.join(cells)
                   + f' | {ended(a)}{same} |')
    out.append('| **All of them** | | ' + ' | '.join(f'**{t[0]:,} ({100 * t[0] / t[1]:.1f}%)**' for t in totals) + ' | |')
    return totals


def main():
    old, new = load('v1.0'), load('v1.1')
    out = ['# Every fight, played properly: the original and the two versions of the patch', '',
           open(os.path.join(ROOT, 'docs', 'fights-intro.md')).read().strip(), '']
    for players in (2, 1):
        out += [f'## {"Two players" if players == 2 else "One player"}, flame and flame', '',
                'Late video frames, and their share of the video frames not spent on loads.', '']
        table(old, new, players, out)
        out.append('')
    open(os.path.join(ROOT, 'docs', 'fights.md'), 'w').write('\n'.join(out))
    print('wrote docs/fights.md')


if __name__ == '__main__':
    main()
