from _common import *
TITLE = 'Matchups'

def build(ctx):
    groups = by(ctx['matches'], lambda m: m.get('arch', 'Unknown'))
    groups = {a: ms for a, ms in groups.items() if sum(match_rec(ms))}
    labels = [f"{a}  {'-'.join(map(str, match_rec(ms)))}" for a, ms in groups.items()]
    return [{'type': 'bar', 'horizontal': True, 'stacked': True, 'labels': labels, 'x_label': 'Matches',
             'series': [{'name': 'Wins', 'values': [match_rec(ms)[0] for ms in groups.values()], 'color': WIN},
                        {'name': 'Losses', 'values': [match_rec(ms)[1] for ms in groups.values()], 'color': LOSS}]},
            {'type': 'note', 'text': 'Unfinished matches are left out. Most archetypes have only a few matches, so treat these as hints.'}]
