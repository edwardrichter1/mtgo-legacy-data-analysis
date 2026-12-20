import json, os, collections
from _common import *
TITLE = 'How you win'
CFG = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'win_types.json'))).items() if not k.startswith('_')}

def win_type(g, c):
    n = sum(1 for src, tg in g.get('last_turn_my_activations', []) if src == c['source'] and c['target'] in tg)
    return c['combo'] if n >= c['min'] else c['otherwise']

def build(ctx):
    blocks = []
    for arch, c in CFG.items():
        won = [(m, g) for m in ctx['matches'] if m.get('my_arch') == arch for g in m['games'] if g['result'] == 'W']
        if not won: continue
        if not any('last_turn_my_activations' in g for _, g in won):
            blocks.append({'type': 'note', 'text': 'These logs were parsed before turn tracking existed; re-run parse_logs.py.'}); continue
        t = collections.Counter(win_type(g, c) for _, g in won); n = len(won)
        blocks.append({'type': 'kpis', 'items': [
            {'label': 'Games won', 'value': str(n), 'sub': arch},
            {'label': c['combo'], 'value': f"{round(100*t[c['combo']]/n)}%", 'sub': f"{t[c['combo']]} wins"},
            {'label': c['otherwise'], 'value': f"{round(100*t[c['otherwise']]/n)}%", 'sub': f"{t[c['otherwise']]} wins"}]})
        rows = []
        for a, mg in by(won, lambda x: x[0].get('arch', 'Unknown')).items():
            tt = collections.Counter(win_type(g, c) for _, g in mg)
            rows.append([a, len(mg), tt[c['combo']], tt[c['otherwise']], f"{round(100*tt[c['combo']]/len(mg))}%"])
        blocks.append({'type': 'table', 'title': 'Wins by matchup', 'columns': ['Opponent archetype', 'Games won', c['combo'], c['otherwise'], 'Combo share'], 'rows': rows})
        g1 = collections.Counter(win_type(g, c) for _, g in won if g['number'] == 1); g23 = collections.Counter(win_type(g, c) for _, g in won if g['number'] > 1)
        blocks.append({'type': 'note', 'text': f"Game 1 wins: {g1[c['combo']]} combo, {g1[c['otherwise']]} {c['otherwise'].lower()}. Games 2 and 3: {g23[c['combo']]} combo, {g23[c['otherwise']]} {c['otherwise'].lower()}. "
                       f"A win counts as the combo when you activated {c['source']} targeting {c['target']} at least {c['min']} times on the game's last turn; early concessions before that count as {c['otherwise'].lower()}."})
    return blocks
