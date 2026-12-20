import json, os, collections
from _common import *
TITLE = 'Against hate cards'
CFG = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hate_cards.json'))).items() if not k.startswith('_')}

def build(ctx):
    blocks = []
    for arch, cards in CFG.items():
        ms = [m for m in ctx['matches'] if m.get('my_arch') == arch]
        later = [(m, g) for m in ms for g in m['games'] if g['result'] and g['number'] > 1]
        if not later: continue
        base = rec([g for _, g in later])
        rows, labels, vals = [], [], []
        for c in cards:
            hit = [(m, g) for m, g in later if c in g['opp_cards']]
            if not hit: continue
            w, l = rec([g for _, g in hit])
            arch_ct = collections.Counter(m.get('arch', 'Unknown') for m, _ in hit)
            rows.append([c, len(hit), fmt_rec(w, l), f"{pct(w, l) - pct(*base):+d} pts" if w + l and sum(base) else '-',
                         ', '.join(f"{a} ({n})" for a, n in arch_ct.most_common(3))])
            labels.append(f"{c}  {w}-{l}"); vals.append(pct(w, l))
        never = [c for c in cards if not any(c in g['opp_cards'] for _, g in later)]
        if not rows: continue
        order = sorted(range(len(rows)), key=lambda i: -rows[i][1])
        blocks += [{'type': 'kpis', 'items': [{'label': 'All games 2 and 3', 'value': f"{pct(*base)}%", 'sub': f"{base[0]}-{base[1]}, {arch}"}]},
                   {'type': 'bar', 'horizontal': True, 'title': 'Game 2 and 3 win % when the opponent showed the card', 'x_label': 'Game win %', 'max': 100,
                    'labels': [labels[i] for i in order], 'series': [{'name': 'Win %', 'values': [vals[i] for i in order], 'color': ACCENT}]},
                   {'type': 'table', 'columns': ['Opponent card', 'Games seen', 'Your record', 'vs. all games 2 and 3', 'Mostly from'], 'rows': [rows[i] for i in order]},
                   {'type': 'note', 'text': "Counts games 2 and 3 where the opponent cast, played, revealed or discarded the card. A card they sided in but never drew isn't counted. Not seen yet: " + (', '.join(never) or 'none') + ". The tracked list is in dashboard/hate_cards.json."}]
    return blocks
