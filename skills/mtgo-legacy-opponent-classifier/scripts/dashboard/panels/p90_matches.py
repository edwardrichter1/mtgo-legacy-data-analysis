from _common import *
TITLE = 'All matches'

def build(ctx):
    rows = []
    for m in reversed(ctx['matches']):
        gs = m['games']
        rows.append([m['start'].replace('T', ' '), event_of(ctx, m), m['opponent'], m.get('arch', 'Unknown'), m.get('confidence', ''),
                     {'W': 'Win', 'L': 'Loss'}.get(m['result'], 'Unfinished'), m.get('games_score', ''),
                     ' '.join(str(g['my_hand']) if g['my_hand'] is not None else '?' for g in gs),
                     ' '.join(('P' if g['on_play'] else 'D') if g['on_play'] is not None else '?' for g in gs)])
    return [{'type': 'table', 'columns': ['Start', 'Event', 'Opponent', 'Archetype', 'Confidence', 'Result', 'Games', 'Hands kept', 'Play/draw'], 'rows': rows}]
