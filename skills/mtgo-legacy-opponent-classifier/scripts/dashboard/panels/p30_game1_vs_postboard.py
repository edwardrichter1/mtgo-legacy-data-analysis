from _common import *
TITLE = 'Game 1 vs. games 2 and 3'

def build(ctx):
    groups = by(ctx['matches'], lambda m: m.get('arch', 'Unknown'))
    labels, pre, post = [], [], []
    for a, ms in groups.items():
        gs = [g for m in ms for g in m['games'] if g['result']]
        p1, p2 = rec([g for g in gs if g['number'] == 1]), rec([g for g in gs if g['number'] > 1])
        if sum(p1) + sum(p2) < 3: continue
        labels.append(f"{a}  G1 {p1[0]}-{p1[1]}, G2/3 {p2[0]}-{p2[1]}"); pre.append(pct(*p1)); post.append(pct(*p2))
    return [{'type': 'bar', 'horizontal': True, 'labels': labels, 'x_label': 'Game win %', 'max': 100,
             'series': [{'name': 'Game 1', 'values': pre, 'color': WIN}, {'name': 'Games 2 and 3', 'values': post, 'color': ACCENT}]},
            {'type': 'note', 'text': 'Archetypes with at least 3 finished games.'}]
