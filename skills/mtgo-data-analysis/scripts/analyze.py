r"""Match report: record, matchups, mulligans, play/draw and sideboard cards.
Usage:
  python3 -I analyze.py <classified.json> --appfiles <AppFiles folder>
      [--carddb <CardDataSource folder>] [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--deck NAME_SUBSTRING]
      [--deck-has CARD,CARD] [--my-arch NAME] [--mine CARD,CARD] [--not-mine CARD,CARD] [--combine] [--format legacy|premodern|...] [--out report.md] [--json report.json]

Saved decks (grouping *.xml) list cards by catalog ID, which the game logs don't use,
so naming them needs MTGO's card database: the CardDataSource folder next to AppFiles
(...\mtgo..tion_<HASH>\Data\CardDataSource). With --carddb, each match is matched to
the saved deck of --format (default legacy; MTGO codes that share a rules file count,
so Premodern includes Hula Hoop) that best fits the cards you showed, and only those matches
are counted. Ties go to the most recently saved deck. A saved deck file only keeps its
latest version, so matches played with an older, since-edited list are matched to the
closest list that still exists. When versions differ by only a few cards, matches can be
split between them arbitrarily: pass --combine to treat every saved deck those matches used as one deck
(sideboard = every card in any version); add --deck NAME to limit it to decks whose
name contains NAME, or --deck-has CARD,CARD to keep only matches whose best-fitting saved deck has every
listed card (main or sideboard), which drops matches played with other variants. --my-arch keeps matches where your own deck (from classify.py) contains
NAME; --mine keeps matches where you showed any of the listed cards, --not-mine drops them.
Without --carddb, every match in the date range is counted and the deck and
sideboard sections are skipped. Sideboard
cards are tracked in games 2 and 3 only when they showed up (cast, played, revealed,
discarded): MTGO does not log sideboarding, so a card sided in but never drawn is
invisible."""
import sys, os, re, glob, json, collections
import xml.etree.ElementTree as ET

arg = lambda k, d=None: sys.argv[sys.argv.index(k)+1] if k in sys.argv else d

def load_decks(folder, fmt):
    decks = []
    for f in glob.glob(os.path.join(folder, '**', 'grouping*.xml'), recursive=True):
        try: r = ET.parse(f).getroot()
        except ET.ParseError: continue
        if r.get('GroupingType') != 'Deck' or r.get('FormatCode') != fmt: continue
        main, side = collections.Counter(), collections.Counter()
        for it in r.findall('Item'):
            (side if it.get('IsSideboard') == 'true' else main)[it.get('CatId')] += int(it.get('Quantity', '1'))
        decks.append(dict(name=r.get('Name'), ts=r.get('Timestamp', ''), main=main, side=side))
    return decks

def load_carddb(folder):
    """Catalog ID -> card name, from MTGO's CardDataSource folder."""
    names = {e.get('id'): e.text for e in ET.parse(os.path.join(folder, 'CARDNAME_STRING.xml')).getroot()}
    raw = {}
    for f in glob.glob(os.path.join(folder, 'client_*.xml')):
        for o in ET.parse(f).getroot().iter('DigitalObject'):
            cid = (o.get('DigitalObjectCatalogID') or '')[4:]
            raw[cid] = {c.tag: (c.get('id') or c.get('value') or '1') for c in o}
    def get(c, key, k=0):
        d = raw.get(c)
        if not d or k > 5: return None
        if key in d: return d[key]
        return get(d['CLONE_ID'], key, k+1) if d.get('CLONE_ID') else None
    out = {}
    for c in raw:
        n = get(c, 'CARDNAME_STRING')
        if n and names.get(n): out[c] = names[n]
    return out

def name_deck(d, db):
    d['main_n'] = collections.Counter(); d['side_n'] = collections.Counter()
    for k, src in (('main_n', d['main']), ('side_n', d['side'])):
        for cid, q in src.items(): d[k][db.get(cid, 'catalog ID ' + cid)] += q

def pick_deck(match, decks):
    seen = set(match['my_cards']); best = None
    for d in decks:
        ov = len(seen & (set(d['main_n']) | set(d['side_n'])))
        miss = len(seen - set(d['main_n']) - set(d['side_n']))
        if ov >= 3 and (best is None or (ov - 2*miss, d['ts']) > best[0]): best = ((ov - 2*miss, d['ts']), d)
    return best[1] if best else None

def rec(games):
    w = sum(1 for g in games if g['result'] == 'W'); l = sum(1 for g in games if g['result'] == 'L')
    return w, l

def fmt_rec(w, l):
    return f"{w}-{l}" + (f" ({round(100*w/(w+l))}%)" if w + l else "")

def pct(a, b): return f"{round(100*a/b)}%" if b else "n/a"

def prepare(argv):
    """Load, filter and deck-match matches. Shared by analyze.py and the dashboard.
    argv: [classified.json, --appfiles X, --carddb Y, --since, --until, --deck, --combine, --format]"""
    a = lambda k, d=None: argv[argv.index(k)+1] if k in argv else d
    rows = json.load(open(argv[0]))
    folder = a('--appfiles')
    if not folder: sys.exit('Pass --appfiles <AppFiles folder> so saved decks can be read.')
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from classify import FORMATS, format_name
    fmt = format_name(a('--format', 'legacy'))
    codes = [c for c, n in FORMATS.items() if n == fmt] or [a('--format')]
    rows = [r for r in rows if r.get('format', fmt) == fmt]
    db = load_carddb(a('--carddb')) if a('--carddb') else None
    decks = [d for c in codes for d in load_decks(folder, c)] if db else []
    for d in decks: name_deck(d, db)
    if a('--deck'): decks = [d for d in decks if a('--deck').lower() in (d['name'] or '').lower()]
    since, until = a('--since', ''), a('--until', '9999')
    M = []
    for r in rows:
        if not (since <= r['start'][:10] <= until): continue
        if db:
            d = pick_deck(r, decks)
            if not d: continue
            if a('--deck-has') and not all(c in d['main_n'] or c in d['side_n'] for c in a('--deck-has').split(',')): continue
            r['deck'] = d
        else: r['deck'] = dict(name='(no card database)', main_n={}, side_n={})
        if a('--my-arch') and a('--my-arch').lower() not in r.get('my_arch', '').lower(): continue
        if a('--mine') and not set(a('--mine').split(',')) & set(r['my_cards']): continue
        if a('--not-mine') and set(a('--not-mine').split(',')) & set(r['my_cards']): continue
        M.append(r)
    if '--combine' in argv and db and M:
        # Weigh each saved version by the matches played with it, so a card that sat in the
        # sideboard of one rarely used version doesn't show up as a sideboard card.
        uses = collections.Counter(id(r['deck']) for r in M)
        used = {id(r['deck']): r['deck'] for r in M}
        c = dict(name=(a('--deck') or a('--my-arch') or 'combined') + ' (all versions)', ts=max(d['ts'] for d in used.values()),
                 main=collections.Counter(), side=collections.Counter(), main_n=collections.Counter(), side_n=collections.Counter())
        side_w, main_only_w = collections.Counter(), collections.Counter()
        for k, d in used.items():
            for n, q in d['main_n'].items():
                c['main_n'][n] = max(c['main_n'][n], q)
                if n not in d['side_n']: main_only_w[n] += uses[k]
            for n in d['side_n']: side_w[n] += uses[k]
        for k, d in used.items():
            for n, q in d['side_n'].items():
                if side_w[n] >= main_only_w[n]: c['side_n'][n] = max(c['side_n'][n], q)
        for r in M: r['deck'] = c
    return dict(matches=M, db=db, fmt=fmt, since=since, until=until, decks=decks)

def main():
    ctx = prepare(sys.argv[1:])
    M, db, fmt, since, until = ctx['matches'], ctx['db'], ctx['fmt'], ctx['since'], ctx['until']
    out = []; J = {}
    P = out.append
    done = [r for r in M if r['result'] != 'unfinished']
    mw = sum(r['result'] == 'W' for r in done); ml = len(done) - mw
    G = [(r, g) for r in M for g in r['games'] if g['result']]
    gw, gl = rec([g for _, g in G])
    P(f"# MTGO report ({fmt}{', ' + since if since else ''}{' to ' + until if until != '9999' else ''})\n")
    P(f"Matches: {fmt_rec(mw, ml)}" + (f", plus {len(M)-len(done)} unfinished" if len(M) > len(done) else '') + f". Games: {fmt_rec(gw, gl)}.\n")
    byd = collections.defaultdict(list)
    for r in M: byd[r['deck']['name']].append(r)
    if not db: P("No --carddb given: counting every match in the date range, and skipping the deck and sideboard sections.\n")
    P("## Decks\n\n| Deck | Matches | Record |\n|---|---|---|")
    for n, rs in byd.items():
        w = sum(x['result'] == 'W' for x in rs); l = sum(x['result'] == 'L' for x in rs)
        P(f"| {n} | {len(rs)} | {fmt_rec(w, l)} |")
    # matchups
    P("\n## Matchups\n\n| Opponent archetype | Matches | Record | Games |\n|---|---|---|---|")
    ba = collections.defaultdict(list)
    for r in M: ba[r.get('arch', 'Unknown')].append(r)
    for a, rs in sorted(ba.items(), key=lambda kv: -len(kv[1])):
        w = sum(x['result'] == 'W' for x in rs); l = sum(x['result'] == 'L' for x in rs)
        P(f"| {a} | {len(rs)} | {fmt_rec(w, l)} | {fmt_rec(*rec([g for x in rs for g in x['games'] if g['result']]))} |")
    J['matches'] = [dict(id=r['id'], start=r['start'], opponent=r['opponent'], arch=r.get('arch'), result=r['result'], deck=r['deck']['name']) for r in M]
    # mulligans
    H = [(r, g) for r, g in G if g['my_hand'] is not None]
    mull = [(r, g) for r, g in H if g['my_hand'] < 7]
    oh = [g for _, g in G if g['opp_hand'] is not None]
    P("\n## Mulligans\n")
    if H:
        avg = sum(g['my_hand'] for _, g in H) / len(H)
        P(f"You mulliganed {len(mull)} of {len(H)} games ({pct(len(mull), len(H))}), averaging {avg:.1f} cards. "
          f"Opponents mulliganed {sum(g['opp_hand'] < 7 for g in oh)} of {len(oh)} ({pct(sum(g['opp_hand'] < 7 for g in oh), len(oh))}).\n")
        P("| Hand kept | Games | Record |\n|---|---|---|")
        for n in sorted({g['my_hand'] for _, g in H}, reverse=True):
            gs = [g for _, g in H if g['my_hand'] == n]; P(f"| {n} | {len(gs)} | {fmt_rec(*rec(gs))} |")
        P("\n| Deck | Games | Mulligan rate |\n|---|---|---|")
        for n in byd:
            gs = [g for r, g in H if r['deck']['name'] == n]
            P(f"| {n} | {len(gs)} | {pct(sum(g['my_hand'] < 7 for g in gs), len(gs))} |")
        days = collections.defaultdict(list)
        for r, g in H: days[r['start'][:10]].append(g)
        P("\n| Day | Games | Mulligan rate |\n|---|---|---|")
        for dname, gs in sorted(days.items()): P(f"| {dname} | {len(gs)} | {pct(sum(g['my_hand'] < 7 for g in gs), len(gs))} |")
    else: P("No hand-size lines found in these logs.")
    # play/draw
    PD = [(r, g) for r, g in G if g['on_play'] is not None]
    P("\n## Play and draw\n")
    if PD:
        on = [g for _, g in PD if g['on_play']]; off = [g for _, g in PD if not g['on_play']]
        P(f"On the play: {fmt_rec(*rec(on))} in {len(on)} games. On the draw: {fmt_rec(*rec(off))} in {len(off)} games.\n")
        g1 = [g for _, g in PD if g['number'] == 1]; g23 = [g for _, g in PD if g['number'] > 1]
        P(f"You were on the play in {sum(g['on_play'] for g in g1)} of {len(g1)} game 1s and {sum(g['on_play'] for g in g23)} of {len(g23)} later games.\n")
        P("| Opponent archetype | On the play | On the draw |\n|---|---|---|")
        for a, rs in sorted(ba.items(), key=lambda kv: -len(kv[1])):
            gs = [g for x in rs for g in x['games'] if g['result'] and g['on_play'] is not None]
            P(f"| {a} | {fmt_rec(*rec([g for g in gs if g['on_play']]))} | {fmt_rec(*rec([g for g in gs if not g['on_play']]))} |")
    else: P("No play/draw lines found in these logs.")
    # sideboard
    if db:
        P("\n## Sideboard cards (games 2 and 3)\n")
        P("A card counts only in games where it showed up; MTGO does not log sideboarding.\n")
    for dn, rs in (byd.items() if db else []):
        d = rs[0]['deck']; later = [g for x in rs for g in x['games'] if g['result'] and g['number'] > 1]
        P(f"### {dn}\n\nAll games 2 and 3: {fmt_rec(*rec(later))}.\n")
        P("| Sideboard card | Copies | Games seen | Record when seen | Matchups seen in |\n|---|---|---|---|---|")
        sb = []
        for name, q in d['side_n'].items():
            seen = [(x, g) for x in rs for g in x['games'] if g['result'] and g['number'] > 1 and name in g['my_cards']]
            note = f" (also {d['main_n'][name]} in main deck, so sightings may be main-deck copies)" if name in d['main_n'] else ''
            g1 = sum(1 for x in rs for g in x['games'] if g['number'] == 1 and name in g['my_cards'])
            if g1 and not note: note = f' (seen in {g1} game 1s: deck may not match)'
            arch = collections.Counter(x.get('arch', 'Unknown') for x, _ in seen)
            sb.append((len(seen), f"| {name}{note} | {q} | {len(seen)} | {fmt_rec(*rec([g for _, g in seen])) if seen else '-'} | {', '.join(f'{a} ({n})' for a, n in arch.most_common()) or '-'} |"))
            J.setdefault('sideboard', []).append(dict(deck=dn, name=name, copies=q, games_seen=len(seen), record=rec([g for _, g in seen])))
        for _, line in sorted(sb, key=lambda t: -t[0]): P(line)
        P('')
    P("Small samples swing a lot; treat any line with under 10 games as a hint.")
    text = '\n'.join(out)
    if arg('--out'): open(arg('--out'), 'w').write(text)
    if arg('--json'): json.dump(J, open(arg('--json'), 'w'), indent=1, ensure_ascii=False)
    print(text)

if __name__ == '__main__':
    main()
