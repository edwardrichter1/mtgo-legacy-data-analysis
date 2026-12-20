from _common import *
TITLE = 'Play and draw'

def build(ctx):
    G = [(m, g) for m, g in finished_games(ctx) if g['on_play'] is not None]
    if not G: return [{'type': 'note', 'text': 'No play/draw lines in these logs.'}]
    on = rec([g for _, g in G if g['on_play']]); off = rec([g for _, g in G if not g['on_play']])
    g1 = [g for _, g in G if g['number'] == 1]
    groups = {a: v for a, v in by(G, lambda mg: mg[0].get('arch', 'Unknown')).items() if len(v) >= 3}
    return [
        {'type': 'kpis', 'items': [
            {'label': 'On the play', 'value': f"{pct(*on)}%" if sum(on) else '-', 'sub': f"{on[0]}-{on[1]}"},
            {'label': 'On the draw', 'value': f"{pct(*off)}%" if sum(off) else '-', 'sub': f"{off[0]}-{off[1]}"},
            {'label': 'Won the die roll', 'value': f"{sum(g['on_play'] for g in g1)} of {len(g1)}", 'sub': 'game 1s on the play'}]},
        {'type': 'bar', 'horizontal': True, 'title': 'Game win % by matchup', 'x_label': 'Game win %', 'max': 100,
         'labels': [f"{a}  play {'-'.join(map(str, rec([g for _, g in v if g['on_play']])))}, draw {'-'.join(map(str, rec([g for _, g in v if not g['on_play']])))}" for a, v in groups.items()],
         'series': [{'name': 'On the play', 'values': [pct(*rec([g for _, g in v if g['on_play']])) for v in groups.values()], 'color': WIN},
                    {'name': 'On the draw', 'values': [pct(*rec([g for _, g in v if not g['on_play']])) for v in groups.values()], 'color': ACCENT}]},
        {'type': 'note', 'text': 'Archetypes with at least 3 finished games.'}]
