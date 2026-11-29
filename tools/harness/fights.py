#!/usr/bin/env python3
"""fights.py [--only S-NN ...] [--players 1 2] [--weapon flame+flame] [--jobs 14] [--again] [--fly-again]
             [--rom ROM --tag NAME]

Has the pilot (pilot.py) play each of the game's fights properly, with one player and with two, then plays each
movie back on the original and on the patched ROM (pilot_replay.py) and logs the difference. The movies, their
states are kept in scratch/fights/ and reused unless --fly-again is given, which has the pilot play them all
afresh and takes an hour or more (a movie fits any ROM that plays the same game). --again plays the kept movies
back again where a result is already kept. --rom is the patched ROM to compare (build/gunstar-patched.md if not given) and --tag a name for it; each
fight's result is kept under that tag, and the table is written to docs/data/fights-WEAPON-TAG.json and printed.
"""
import argparse, json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(ROOT, 'scratch', 'fights')
PATCHED = os.path.join(ROOT, 'build', 'gunstar-patched.md')
# The ledge boss of the final stage (6-5) falls in slow motion when it's beaten: its handler runs a delay loop for 84
# frames (docs/notes/stages.md). Those late frames are the game's own and are the same on every ROM.
# Every boss and mid-boss. Of the dice palace's rooms, the mazes aren't fights and the mud man forbids flame.
FIGHTS = ['0-1', '0-7', '1-6', '2-1', '2-3', '2-5', '2-7', '3-4', '3-5', '3-7', '3-8', '3-9', '3-10', '3-12', '3-15',
          '3-16', '3-17', '4-5', '4-6', '5-1', '5-7', '5-9', '6-2', '6-4', '6-5', '6-6', '6-7']


def one(fight, players, weapon, limit, again, rom=PATCHED, tag='patched', fly=False):
    import pilot_replay
    stage, section = map(int, fight.split('-'))
    name = os.path.join(FOLDER, f'{stage}-{section:02d}-{players}p-{weapon}')
    movie, result = name + '.json', name + f'.result-{tag}.json'
    if os.path.exists(result) and not again and not fly and os.path.getmtime(result) > os.path.getmtime(rom):
        return json.load(open(result))
    if not os.path.exists(movie) or fly:
        log = open(name + '.txt', 'w')
        code = subprocess.call([os.path.join(HERE, 'pilot.py'), '--stage', str(stage), '--section', str(section), '--players',
                                str(players), '--weapon', weapon, '--limit', str(limit), '--out', movie], stdout=log, stderr=log)
        if code or not os.path.exists(movie):
            return dict(fight=fight, players=players, failed=f'the pilot stopped (see {name}.txt)')
    m = json.load(open(movie))
    runs = [pilot_replay.play(rom, m, movie + '.state', players) for rom in (None, rom)]
    count, bad = pilot_replay.compare(*runs)
    row = dict(fight=fight, players=players, weapon=weapon, outcome=m['outcome'], game_frames=runs[0]['frames'],
               vitality=m['vitality'], compared=count, differs_from=bad)
    for tag, r in zip(('original', 'patched'), runs):
        seconds = {}
        for n in r['late_at']:
            seconds[n // 300] = seconds.get(n // 300, 0) + 1
        row[tag] = dict(video=r['video'], late=r['late'], held=r['held'], frames=r['frames'],
                        late_by_five_seconds=[seconds.get(i, 0) for i in range(r['frames'] // 300 + 1)])
    json.dump(row, open(result, 'w'))
    return row


def title(fight):
    stage, section = map(int, fight.split('-'))
    return sections.SECTIONS[stage][section][-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*'); ap.add_argument('--players', nargs='*', type=int, default=[1, 2])
    ap.add_argument('--weapon', default='flame+flame'); ap.add_argument('--jobs', type=int, default=14)
    ap.add_argument('--limit', type=int, default=7200); ap.add_argument('--again', action='store_true')
    ap.add_argument('--fly-again', action='store_true')
    ap.add_argument('--rom', default=PATCHED); ap.add_argument('--tag', default='patched')
    a = ap.parse_args()
    os.makedirs(FOLDER, exist_ok=True)
    rows = []
    with ProcessPoolExecutor(a.jobs) as pool:
        jobs = [pool.submit(one, f, p, a.weapon, a.limit, a.again, os.path.abspath(a.rom), a.tag, a.fly_again) for p in sorted(a.players, reverse=True) for f in (a.only or FIGHTS)]
        for job in as_completed(jobs):
            row = job.result(); rows.append(row)
            print('done', row['fight'], row['players'], row.get('outcome') or row.get('failed'), flush=True)
    rows.sort(key=lambda r: (r['players'], [int(x) for x in r['fight'].split('-')]))
    if not a.only:
        json.dump(rows, open(os.path.join(ROOT, 'docs', 'data', f'fights-{a.weapon}-{a.tag}.json'), 'w'), indent=1)
    for row in rows:
        if 'failed' in row:
            print(f'{row["fight"]:5} {row["players"]}p  {row["failed"]}'); continue
        o, p = row['original'], row['patched']
        pct = lambda r: 100 * r['late'] / max(1, r['video'] - r['held'])
        same = 'same game' if row['differs_from'] is None else f'DIFFERS from frame {row["differs_from"]}'
        print(f'{row["fight"]:5} {row["players"]}p  {row["game_frames"] / 60:5.1f} s of game  original {o["late"]:5} late ({pct(o):4.1f}%)  '
              f'patched {p["late"]:5} late ({pct(p):4.1f}%)  vitality {row["vitality"][0]} to {row["vitality"][1]}  {same}  {row["outcome"]}')


if __name__ == '__main__':
    main()
