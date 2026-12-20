from _common import *
TITLE = 'Overview'

def build(ctx):
    M = ctx['matches']; G = finished_games(ctx)
    mw, ml = match_rec(M); gw, gl = rec([g for _, g in G])
    g1 = rec([g for _, g in G if g['number'] == 1]); g23 = rec([g for _, g in G if g['number'] > 1])
    unf = sum(m['result'] == 'unfinished' for m in M)
    return [{'type': 'kpis', 'items': [
        {'label': 'Match win rate', 'value': f"{pct(mw, ml)}%" if mw + ml else '-', 'sub': f"{mw}-{ml}" + (f", {unf} unfinished" if unf else '')},
        {'label': 'Game record', 'value': f"{gw}-{gl}", 'sub': f"{pct(gw, gl)}% of games" if gw + gl else ''},
        {'label': 'Game 1', 'value': f"{g1[0]}-{g1[1]}", 'sub': f"{pct(*g1)}%" if sum(g1) else ''},
        {'label': 'Games 2 and 3', 'value': f"{g23[0]}-{g23[1]}", 'sub': f"{pct(*g23)}%" if sum(g23) else ''},
    ]}]
