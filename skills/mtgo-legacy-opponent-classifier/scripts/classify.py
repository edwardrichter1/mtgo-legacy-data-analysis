"""Classify each opponent's archetype from the cards they showed.
Usage: python3 -I classify.py <matches.json> <out.json> [--rules rules.json] [--cardinfo cardinfo.json]
Adds arch, confidence (Certain/Likely/Probable/Guess/Unknown), evidence, colors."""
import sys, json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d=None: sys.argv[sys.argv.index(k)+1] if k in sys.argv else d
RULES = json.load(open(arg('--rules', os.path.join(HERE, 'rules.json'))))
A = {a: tuple(v) for a, v in RULES['archetypes'].items()}
PRIO = RULES['priority']; CUT = PRIO.index(RULES['combo_cutoff'])
ci = arg('--cardinfo'); INFO = json.load(open(ci)) if ci else {}
# Fallback colours from lands when no card database is supplied
LANDC = {'Plains':'W','Island':'U','Swamp':'B','Mountain':'R','Forest':'G',
 'Tundra':'WU','Underground Sea':'UB','Badlands':'BR','Taiga':'RG','Savannah':'GW','Scrubland':'WB','Volcanic Island':'UR','Bayou':'BG','Plateau':'RW','Tropical Island':'GU',
 'Hallowed Fountain':'WU','Watery Grave':'UB','Blood Crypt':'BR','Stomping Ground':'RG','Temple Garden':'GW','Godless Shrine':'WB','Steam Vents':'UR','Overgrown Tomb':'BG','Sacred Foundry':'RW','Breeding Pool':'GU'}
W = {}
for a, (d, s, u) in A.items():
    for c in d: W.setdefault(c, {})[a] = 10
    for c in s: W.setdefault(c, {})[a] = max(3, W.get(c, {}).get(a, 0))
    for c in u: W.setdefault(c, {})[a] = max(1, W.get(c, {}).get(a, 0))
CM = {'COLOR_WHITE':'W','COLOR_BLUE':'U','COLOR_BLACK':'B','COLOR_RED':'R','COLOR_GREEN':'G'}
def colors(cs):
    out = set()
    for c in cs:
        i = INFO.get(c)
        if i and i.get('color') and not i.get('land'):
            out |= {CM[p] for p in i['color'].split('|') if p in CM}
        elif not INFO and c in LANDC: out |= set(LANDC[c])
    return ''.join(k for k in 'WUBRG' if k in out)

def classify(cs):
    seen = set(cs); sc = collections.Counter(); ev = collections.defaultdict(list)
    for c in seen:
        for a, w in W.get(c, {}).items(): sc[a] += w; ev[a].append(c)
    col = colors(seen)
    defs = [a for a in PRIO if any(c in seen for c in A[a][0])]
    if defs:
        a = defs[0]
        best = a if PRIO.index(a) < CUT else max(defs, key=lambda x: (sc[x], -PRIO.index(x)))
        others = [x for x in defs if x != best and PRIO.index(x) >= CUT]
        if PRIO.index(best) < CUT: conf = 'Certain'
        elif not others: conf = 'Likely' if sc[best] >= 13 else 'Probable'
        else: conf = 'Probable' if sc[best] >= max(sc[x] for x in others) + 5 else 'Guess'
        evid = sorted(c for c in ev[best] if W[c][best] >= 3) or sorted(ev[best])
        if best == 'Izzet Delver' and 'U' not in col and 'B' in col: best = 'Rakdos Tempo'
        return best, conf, evid, col
    if 'Show and Tell' in seen: return 'Show and Tell (variant unclear)', 'Probable', ['Show and Tell'], col
    if sc:
        best, top = sc.most_common(1)[0]
        second = sc.most_common(2)[1][1] if len(sc) > 1 else 0
        if top >= 4 and top >= second + 2: return best, 'Probable', sorted(ev[best]), col
    H = RULES['color_heuristics']
    if INFO:
        creatures = [c for c in seen if INFO.get(c, {}).get('creature') and not INFO[c].get('land')]
        if col == 'W' and len(creatures) >= 2:
            return H['mono_white_creatures'], 'Probable', ['mono-white creatures: ' + ', '.join(sorted(creatures)[:5])], col
    for k in ('blue_black_tempo_cards', 'izzet_cards'):
        h = H[k]; hit = seen & set(h['cards'])
        if col in h['colors'] and hit: return h['archetype'], 'Guess', sorted(hit), col
    if sc:
        best, top = sc.most_common(1)[0]
        if top >= 3: return best, 'Guess', sorted(ev[best]), col
    return 'Unknown', 'Unknown', [], col

if __name__ == '__main__':
    rows = json.load(open(sys.argv[1]))
    for r in rows:
        r['arch'], r['confidence'], r['evidence'], r['opp_colors'] = classify(r['opp_cards'])
    json.dump(rows, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
    for r in rows: print(r['start'], r['opponent'], r['result'], r['games_score'], '|', r['arch'], f"({r['confidence']})", '|', ', '.join(r['evidence'][:4]))
