from _common import *
TITLE = 'Your decks'

def build(ctx):
    groups = {a: ms for a, ms in by(ctx['matches'], lambda m: m.get('my_arch', 'Unknown')).items() if sum(match_rec(ms))}
    if len(groups) < 2: return [{'type': 'note', 'text': 'Only one deck in this range: ' + (next(iter(groups)) if groups else 'none') + '.'}]
    rows = []
    for a, ms in groups.items():
        w, l = match_rec(ms); days = sorted(m['start'][:10] for m in ms)
        rows.append([a, len(ms), fmt_rec(w, l), f"{days[0]} to {days[-1]}"])
    return [{'type': 'bar', 'horizontal': True, 'stacked': True, 'x_label': 'Matches',
             'labels': [f"{a}  {'-'.join(map(str, match_rec(ms)))}" for a, ms in groups.items()],
             'series': [{'name': 'Wins', 'values': [match_rec(ms)[0] for ms in groups.values()], 'color': WIN},
                        {'name': 'Losses', 'values': [match_rec(ms)[1] for ms in groups.values()], 'color': LOSS}]},
            {'type': 'table', 'columns': ['Your deck', 'Matches', 'Record', 'Played'], 'rows': rows},
            {'type': 'note', 'text': "Your deck is named by running this format's opponent rules on the cards you showed."}]
