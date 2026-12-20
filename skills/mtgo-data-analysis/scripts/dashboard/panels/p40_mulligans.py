from _common import *
TITLE = 'Mulligans'

def build(ctx):
    G = [(m, g) for m, g in finished_games(ctx) if g['my_hand'] is not None]
    if not G: return [{'type': 'note', 'text': 'No hand-size lines in these logs.'}]
    mull = sum(g['my_hand'] < 7 for _, g in G); opp = [g for _, g in G if g['opp_hand'] is not None]
    sizes = sorted({g['my_hand'] for _, g in G}, reverse=True)
    blocks = [
        {'type': 'kpis', 'items': [
            {'label': 'Your mulligan rate', 'value': f"{round(100*mull/len(G))}%", 'sub': f"{mull} of {len(G)} games"},
            {'label': 'Average hand kept', 'value': f"{sum(g['my_hand'] for _, g in G)/len(G):.1f}", 'sub': 'cards'},
            {'label': "Opponents' mulligan rate", 'value': f"{round(100*sum(g['opp_hand'] < 7 for g in opp)/len(opp))}%" if opp else '-', 'sub': 'baseline'}]},
        {'type': 'bar', 'title': 'Game win % by hand size kept', 'labels': [f"{n} cards  {'-'.join(map(str, rec([g for _, g in G if g['my_hand'] == n])))}" for n in sizes],
         'y_label': 'Game win %', 'max': 100,
         'series': [{'name': 'Win %', 'values': [pct(*rec([g for _, g in G if g['my_hand'] == n])) for n in sizes], 'color': WIN}]}]
    ev = dict(sorted(by(G, lambda mg: event_of(ctx, mg[0])).items(), key=lambda kv: min(m['start'] for m, _ in kv[1])))
    if ctx.get('events'):  # by-event view only when event windows are given (no by-day chart)
        blocks.append({'type': 'bar', 'title': 'Mulligan rate by event', 'labels': [f"{k}  ({len(v)} games)" for k, v in ev.items()],
         'y_label': 'Games mulliganed %', 'max': 100,
         'series': [{'name': 'Mulligan %', 'values': [round(100*sum(g['my_hand'] < 7 for _, g in v)/len(v)) for v in ev.values()], 'color': ACCENT}]})
    return blocks
