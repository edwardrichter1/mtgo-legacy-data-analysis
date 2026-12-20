import collections
from _common import *
TITLE = 'Sideboard cards'

def build(ctx):
    if not ctx.get('db'): return [{'type': 'note', 'text': 'Pass --carddb <CardDataSource folder> to name your sideboard cards.'}]
    blocks = []
    for dn, ms in by(ctx['matches'], lambda m: m['deck']['name']).items():
        d = ms[0]['deck']; later = [g for m in ms for g in m['games'] if g['result'] and g['number'] > 1]
        rows = []
        for name, q in d['side_n'].items():
            seen = [(m, g) for m in ms for g in m['games'] if g['result'] and g['number'] > 1 and name in g['my_cards']]
            w, l = rec([g for _, g in seen])
            arch = collections.Counter(m.get('arch', 'Unknown') for m, _ in seen)
            rows.append([name + (' *' if name in d['main_n'] else ''), q, len(seen), fmt_rec(w, l) if seen else '-',
                         ', '.join(f"{a} ({n})" for a, n in arch.most_common()) or '-'])
        rows.sort(key=lambda r: -r[2])
        blocks += [{'type': 'table', 'title': f"{dn}: all games 2 and 3 {fmt_rec(*rec(later))}",
                    'columns': ['Card', 'Copies', 'Games seen', 'Record when seen', 'Matchups'], 'rows': rows}]
    blocks.append({'type': 'note', 'text': "Games 2 and 3 where the card showed up. MTGO doesn't log sideboarding, so a card brought in but never drawn isn't counted. * also in the main deck, so a sighting may be a main-deck copy."})
    return blocks
