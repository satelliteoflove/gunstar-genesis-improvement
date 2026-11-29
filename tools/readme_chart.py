#!/usr/bin/env python3
"""Draw the README's chart: how long frames of game take, the original against the patch.

    tools/readme_chart.py [NAME]      (default 2p-flame; writes docs/img/frame-times-{light,dark}.svg)

From docs/data/frame-times-NAME.json, which tools/frame_times.py measures. Two static
pictures, one for GitHub's light theme and one for its dark one, since GitHub shows a
README's images but runs none of its scripts. The form is the one the Super Fire Pro
Wrestling X Premium patch's chart has.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLES = {'2p-flame': 'The whole game, two players with flame'}
THEMES = {'light': dict(ink='#191919', ink2='#666666', grid='#e7e7e7', orig='#8e8e8e', new='#257de0', late='#f6f6f6'),
          'dark': dict(ink='#efefef', ink2='#9c9c9c', grid='#303030', orig='#8a8a8a', new='#338ced', late='#161b22')}
W, H, L, R, T, B = 760, 380, 52, 16, 74, 62
N, LO, STEP = 24, 0.20, 0.05                      # bars of 5% of a video frame, from 20% to 140%
LINES = 262                                       # scanlines in one video frame


def bar(x, y, w, base, r=3):                      # rounded at the top, square on the baseline
    r = min(r, w / 2, base - y)
    return 'M%.1f,%.1f V%.1f Q%.1f,%.1f %.1f,%.1f H%.1f Q%.1f,%.1f %.1f,%.1f V%.1f Z' % (
        x, base, y + r, x, y, x + r, y, x + w - r, x + w, y, x + w, y + r, base)


def shares(counts):
    """The share of frames in each bar, and the share that were late."""
    counts = {int(lines): n for lines, n in counts.items()}
    total = sum(counts.values())
    bins = [0] * N
    for lines, n in counts.items():
        bins[max(0, min(N - 1, int((lines / LINES - LO) / STEP)))] += n
    return [b / total for b in bins], sum(n for lines, n in counts.items() if lines > LINES) / total, total


def draw(title, orig, new, c):
    so, late_o, _ = shares(orig)
    sn, late_n, _ = shares(new)
    pw, ph = W - L - R, H - T - B
    bw = pw / N
    ymax = 0.16
    base = T + ph
    Y = lambda v: T + ph * (1 - v / ymax)
    X = lambda load: L + (load - LO) / STEP * bw
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
         'aria-label="%s: share of frames by how long they take, original and patched">' % (W, H, W, H, title),
         '<style>text{font:13px system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;fill:%s}.d{fill:%s}.t{font-size:15px;font-weight:600}'
         '.g{stroke:%s;stroke-width:1}</style>' % (c['ink'], c['ink2'], c['grid']),
         '<text class="t" x="%d" y="20">%s: how long each frame of the game\'s work takes</text>' % (L, title),
         '<rect x="%d" y="38" width="12" height="12" rx="3" fill="%s"/><text class="d" x="%d" y="49">Original</text>' % (L, c['orig'], L + 18),
         '<rect x="%d" y="38" width="12" height="12" rx="3" fill="%s"/><text class="d" x="%d" y="49">Patched</text>' % (L + 92, c['new'], L + 110),
         '<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s"/>' % (X(1.0), T, W - R - X(1.0), ph, c['late'])]
    for v in (0, .04, .08, .12, .16):
        s.append('<line class="g" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/><text class="d" x="%d" y="%.1f" text-anchor="end">%d%%</text>'
                 % (L, W - R, Y(v), Y(v), L - 8, Y(v) + 4, round(v * 100)))
    w = (bw - 6) / 2
    for i in range(N):
        x0 = L + i * bw + 2
        for j, (v, col) in enumerate(((so[i], c['orig']), (sn[i], c['new']))):
            if v * ph / ymax >= 0.5:
                s.append('<path d="%s" fill="%s"/>' % (bar(x0 + j * (w + 2), Y(v), w, base), col))
    s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (L, W - R, base, base, c['ink2']))
    for v in (0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4):
        s.append('<text class="d" x="%.1f" y="%d" text-anchor="%s">%d%%</text>'
                 % (X(v), base + 18, 'end' if v > 1.39 else 'start' if v < 0.21 else 'middle', round(v * 100)))
    s.append('<text class="d" x="%.1f" y="%d" text-anchor="middle">time to finish one frame\'s work, as a share of one video frame (a 60th of a second)</text>' % (L + pw / 2, H - 12))
    s.append('<text class="d" x="%d" y="%d">share of frames</text>' % (L - 44, T - 10))
    s.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%.1f" stroke="%s" stroke-width="1.5" stroke-dasharray="2 4"/>' % (X(1.0), X(1.0), T, base, c['ink']))
    tx = X(1.0) + 10
    s.append('<text x="%.1f" y="%d" font-weight="600">Too late: the game slows down</text>' % (tx, T + 16))
    s.append('<text class="d" x="%.1f" y="%d">Original: %.1f%% of frames</text>' % (tx, T + 35, 100 * late_o))
    s.append('<text class="d" x="%.1f" y="%d">Patched: %s%%</text>' % (tx, T + 53, ('%.2f' if late_n < 0.01 else '%.1f') % (100 * late_n)))
    s.append('</svg>')
    return '\n'.join(s) + '\n'


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else '2p-flame'
    data = json.load(open(os.path.join(ROOT, 'docs', 'data', f'frame-times-{name}.json')))
    out = os.path.join(ROOT, 'docs', 'img')
    os.makedirs(out, exist_ok=True)
    for theme, colors in THEMES.items():
        open(os.path.join(out, f'frame-times-{theme}.svg'), 'w').write(
            draw(TITLES.get(name, name), data['original'], data['patched'], colors))
    for which in ('original', 'patched'):
        bins, late, total = shares(data[which])
        peak = max(range(N), key=lambda i: bins[i])
        print(f'{which}: {total} frames, {100 * late:.2f}% late, most often {100 * (LO + peak * STEP):.0f}% to '
              f'{100 * (LO + (peak + 1) * STEP):.0f}% of a video frame')


if __name__ == '__main__':
    main()
