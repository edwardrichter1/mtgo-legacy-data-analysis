"""Helpers shared by dashboard panels."""
import collections

WIN = '#257de0'; LOSS = '#b3b3b3'; ACCENT = '#f47230'

def rec(games):
    w = sum(1 for g in games if g['result'] == 'W'); l = sum(1 for g in games if g['result'] == 'L')
    return w, l

def pct(w, l): return round(100 * w / (w + l)) if w + l else None

def fmt_rec(w, l):
    return f"{w}-{l}" + (f" ({pct(w, l)}%)" if w + l else "")

def finished_games(ctx):
    """[(match, game)] for every game with a result."""
    return [(m, g) for m in ctx['matches'] for g in m['games'] if g['result']]

def match_rec(matches):
    return sum(m['result'] == 'W' for m in matches), sum(m['result'] == 'L' for m in matches)

def by(items, key):
    out = collections.defaultdict(list)
    for it in items: out[key(it)].append(it)
    return dict(sorted(out.items(), key=lambda kv: -len(kv[1])))

def event_of(ctx, m):
    """Event name for a match: from --events windows if given, else its date."""
    for e in ctx.get('events', []):
        if e['start'] <= m['start'] <= e.get('end', '9999'): return e['name']
    return m['start'][:10]
