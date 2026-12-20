from _common import *
TITLE = 'Game length'
CAP = 11  # turns at or past this go into one "11+" bucket

def build(ctx):
    G = [(m, g) for m, g in finished_games(ctx) if g.get('turns')]
    if not G: return [{'type': 'note', 'text': 'No turn lines in these logs; re-run parse_logs.py.'}]
    buckets = [f"Turn {t}" for t in range(1, CAP)] + [f"Turn {CAP}+"]
    b = lambda t: min(t, CAP) - 1
    used = sorted({b(g['turns']) for _, g in G}); lo, hi = used[0], used[-1]
    rows = [[m.get('arch', 'Unknown'), b(g['turns']) - lo, 1 if g['result'] == 'W' else 0] for m, g in G]
    groups = [a for a, v in by(G, lambda mg: mg[0].get('arch', 'Unknown')).items()]
    avg_w = [g['turns'] for _, g in G if g['result'] == 'W']; avg_l = [g['turns'] for _, g in G if g['result'] == 'L']
    return [{'type': 'kpis', 'items': [
                {'label': 'Average game length', 'value': f"{sum(g['turns'] for _, g in G)/len(G):.1f}", 'sub': 'turns'},
                {'label': 'Your wins end on', 'value': f"{sum(avg_w)/len(avg_w):.1f}" if avg_w else '-', 'sub': 'turns on average'},
                {'label': 'Your losses end on', 'value': f"{sum(avg_l)/len(avg_l):.1f}" if avg_l else '-', 'sub': 'turns on average'}]},
            {'type': 'filter_bar', 'title': 'Game win % by the turn the game ended', 'filter_label': 'Opponent', 'groups': groups,
             'buckets': buckets[lo:hi+1], 'rows': rows, 'y_label': 'Game win %'},
            {'type': 'note', 'text': "Turns are MTGO's turn count, which counts both players' turns: turn 3 is the first player's second turn. A game that ended by concession counts at the turn it was conceded."}]
