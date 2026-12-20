"""Work out each match's format and classify the opponent's (and your own) archetype.
Usage:
  python3 -I classify.py <matches.json> <out.json>
      [--appfiles <AppFiles folder> --carddb <CardDataSource folder>]   # detect format per match
      [--format legacy|premodern|...]                                    # or force one format
      [--cardinfo cardinfo.json]

Format: with --appfiles and --carddb, each match takes the format of the saved deck that best
fits the cards you showed (rules/formats.json maps MTGO format codes to rules files, so Hula
Hoop counts as Premodern). --format forces one format for every match. With neither, matches
keep any 'format' they already have, else default to legacy.

Adds per match: format, arch, confidence (Certain/Likely/Probable/Guess/Unknown/Unclassified),
evidence, opp_colors, my_arch. A format with no rules/<format>.json gets 'Unclassified'."""
import sys, json, os, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
RULES_DIR = os.path.join(HERE, 'rules')
FORMATS = {k: v for k, v in json.load(open(os.path.join(RULES_DIR, 'formats.json'))).items() if not k.startswith('_')}

LANDC = {'Plains':'W','Island':'U','Swamp':'B','Mountain':'R','Forest':'G',
 'Tundra':'WU','Underground Sea':'UB','Badlands':'BR','Taiga':'RG','Savannah':'GW','Scrubland':'WB','Volcanic Island':'UR','Bayou':'BG','Plateau':'RW','Tropical Island':'GU',
 'Hallowed Fountain':'WU','Watery Grave':'UB','Blood Crypt':'BR','Stomping Ground':'RG','Temple Garden':'GW','Godless Shrine':'WB','Steam Vents':'UR','Overgrown Tomb':'BG','Sacred Foundry':'RW','Breeding Pool':'GU',
 'Adarkar Wastes':'WU','Underground River':'UB','Sulfurous Springs':'BR','Karplusan Forest':'RG','Brushland':'GW','Caves of Koilos':'WB','Shivan Reef':'UR','Llanowar Wastes':'BG','Battlefield Forge':'RW','Yavimaya Coast':'GU'}
CM = {'COLOR_WHITE':'W','COLOR_BLUE':'U','COLOR_BLACK':'B','COLOR_RED':'R','COLOR_GREEN':'G'}

def format_name(code_or_name):
    """'CLEGACY' -> 'legacy'; 'legacy' -> 'legacy'."""
    return FORMATS.get(code_or_name, code_or_name.lower() if code_or_name else 'unknown')

class Ruleset:
    def __init__(self, path, info=None):
        R = json.load(open(path)); self.R = R; self.info = info or {}
        self.A = {a: tuple(v) for a, v in R['archetypes'].items()}
        self.prio = R['priority']; self.cut = self.prio.index(R['combo_cutoff'])
        self.W = {}
        for a, (d, s, u) in self.A.items():
            for c in d: self.W.setdefault(c, {})[a] = 10
            for c in s: self.W.setdefault(c, {})[a] = max(3, self.W.get(c, {}).get(a, 0))
            for c in u: self.W.setdefault(c, {})[a] = max(1, self.W.get(c, {}).get(a, 0))

    def colors(self, cs):
        out = set()
        for c in cs:
            i = self.info.get(c)
            if i and i.get('color') and not i.get('land'):
                out |= {CM[p] for p in i['color'].split('|') if p in CM}
            elif not self.info and c in LANDC: out |= set(LANDC[c])
        return ''.join(k for k in 'WUBRG' if k in out)

    def relabel(self, best, col, seen=()):
        """Rename an archetype by colors or cards. colors_lack/colors_have must all hold; if
        colors_any or cards_any is given, at least one of those must also hit."""
        for r in self.R.get('relabel', []):
            if best != r['from']: continue
            if r.get('colors_lack') and r['colors_lack'] in col: continue
            if not all(ch in col for ch in r.get('colors_have', '')): continue
            anys = [k for k in ('colors_any', 'cards_any') if k in r]
            if anys and not (any(ch in col for ch in r.get('colors_any', '')) or set(r.get('cards_any', [])) & set(seen)): continue
            return r['to']
        return best

    def classify(self, cs):
        a, conf, evid, col = self._classify(cs)
        return self.relabel(a, col, set(cs)), conf, evid, col

    def _classify(self, cs):
        seen = set(cs); sc = collections.Counter(); ev = collections.defaultdict(list); W = self.W
        for c in seen:
            for a, w in W.get(c, {}).items(): sc[a] += w; ev[a].append(c)
        col = self.colors(seen)
        defs = [a for a in self.prio if any(c in seen for c in self.A[a][0])]
        if defs:
            a = defs[0]; P = self.prio.index
            best = a if P(a) < self.cut else max(defs, key=lambda x: (sc[x], -P(x)))
            others = [x for x in defs if x != best and P(x) >= self.cut]
            if P(best) < self.cut: conf = 'Certain'
            elif not others: conf = 'Likely' if sc[best] >= 13 else 'Probable'
            else: conf = 'Probable' if sc[best] >= max(sc[x] for x in others) + 5 else 'Guess'
            evid = sorted(c for c in ev[best] if W[c][best] >= 3) or sorted(ev[best])
            return best, conf, evid, col
        for card, label in self.R.get('fallback_cards', {}).items():
            if card in seen: return label, 'Probable', [card], col
        if sc:
            best, top = sc.most_common(1)[0]
            second = sc.most_common(2)[1][1] if len(sc) > 1 else 0
            if top >= 4 and top >= second + 2: return best, 'Probable', sorted(ev[best]), col
        for h in self.R.get('heuristics', []):
            if h.get('needs') == 'mono_white_creatures':
                if self.info:
                    cr = [c for c in seen if self.info.get(c, {}).get('creature') and not self.info[c].get('land')]
                    if col == 'W' and len(cr) >= 2: return h['archetype'], 'Probable', ['mono-white creatures: ' + ', '.join(sorted(cr)[:5])], col
                continue
            hit = seen & set(h['cards'])
            if col in h['colors'] and hit: return h['archetype'], 'Guess', sorted(hit), col
        if sc:
            best, top = sc.most_common(1)[0]
            if top >= 3: return best, 'Guess', sorted(ev[best]), col
        return 'Unknown', 'Unknown', [], col

_cache = {}
def ruleset(fmt, info=None):
    if fmt not in _cache:
        p = os.path.join(RULES_DIR, f'{fmt}.json')
        _cache[fmt] = Ruleset(p, info) if os.path.exists(p) else None
    return _cache[fmt]

def classify(cards, fmt='legacy', info=None):
    rs = ruleset(fmt, info)
    return rs.classify(cards) if rs else ('Unclassified', 'Unclassified', [], '')

def detect_formats(rows, appfiles, carddb):
    sys.path.insert(0, HERE); import analyze
    db = analyze.load_carddb(carddb); decks = []
    codes = set()
    for f in glob.glob(os.path.join(appfiles, '**', 'grouping*.xml'), recursive=True):
        try:
            import xml.etree.ElementTree as ET; codes.add(ET.parse(f).getroot().get('FormatCode'))
        except Exception: pass
    for code in filter(None, codes):
        for d in analyze.load_decks(appfiles, code): analyze.name_deck(d, db); d['code'] = code; decks.append(d)
    for r in rows:
        d = analyze.pick_deck(r, decks)
        r['format'] = format_name(d['code']) if d else 'unknown'

if __name__ == '__main__':
    arg = lambda k, d=None: sys.argv[sys.argv.index(k)+1] if k in sys.argv else d
    rows = json.load(open(sys.argv[1]))
    info = json.load(open(arg('--cardinfo'))) if arg('--cardinfo') else None
    if arg('--format'):
        for r in rows: r['format'] = format_name(arg('--format'))
    elif arg('--appfiles') and arg('--carddb'):
        detect_formats(rows, arg('--appfiles'), arg('--carddb'))
    else:
        for r in rows: r.setdefault('format', 'legacy')
    for r in rows:
        r['arch'], r['confidence'], r['evidence'], r['opp_colors'] = classify(r['opp_cards'], r['format'], info)
        r['my_arch'] = classify(r['my_cards'], r['format'], info)[0]
    json.dump(rows, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
    fc = collections.Counter(r['format'] for r in rows)
    print(len(rows), 'matches by format:', ', '.join(f'{k} {v}' for k, v in fc.most_common()))
    if '--verbose' in sys.argv:
        for r in rows: print(r['start'], r['format'], r['opponent'], r['result'], r['games_score'], '|', r['arch'], f"({r['confidence']})", '|', ', '.join(r['evidence'][:4]))
