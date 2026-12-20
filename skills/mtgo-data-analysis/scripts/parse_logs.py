"""Parse MTGO Match_GameLog_*.dat files into matches.json.
Usage: python3 -I parse_logs.py <AppFiles folder> <out.json> --me <YOUR_MTGO_USERNAME>

Per match: id, start (PC local time), opponent, result (W/L/unfinished), game score,
my_cards / opp_cards (every card seen across the match), and a `games` list.
Per game: number, result (W/L/None if unfinished), on_play (True/False/None),
my_hand / opp_hand (cards kept after mulligans), turns (last turn number reached),
last_turn_player, last_turn_my_activations ([source card, [target cards]] for each ability
you activated on the game's last turn), my_cards / opp_cards seen that game,
and my_catids (card name -> MTGO catalog IDs seen, used to match sideboard cards)."""
import sys, re, glob, os, json, datetime, collections

def read_dat(path):
    """MTGO .NET BinaryWriter format: header, then (8-byte ticks, who, message)."""
    b = open(path, 'rb').read(); i = 0
    def s():
        nonlocal i; n = 0; sh = 0
        while True:
            c = b[i]; i += 1; n |= (c & 127) << sh; sh += 7
            if c < 128: break
        v = b[i:i+n].decode('utf-8', 'replace'); i += n; return v
    out = []
    try:
        i = 2; s(); i += 2; s()
        while i < len(b):
            t = int.from_bytes(b[i:i+8], 'little') & ((1 << 62) - 1); i += 8
            who = s(); msg = s()
            ts = datetime.datetime(1, 1, 1) + datetime.timedelta(microseconds=t // 10)
            out.append((ts, who, msg))
    except Exception:
        pass
    return out

C = r'@\[(.*?)@:'
CID = r'@\[(.*?)@:(\d+),'
NUM = {'seven': 7, 'six': 6, 'five': 5, 'four': 4, 'three': 3, 'two': 2, 'one': 1, 'zero': 0}

def cards_in(v, pattern=C):
    """Cards revealed by one event (text after the player's name)."""
    if re.match(r'(casts|plays|cycles|activates an ability of|puts @)', v): return re.findall(pattern, v)[:1]
    if v.startswith('reveals'):
        p = re.split(r'@\]: |ability: |, containing ', v, maxsplit=1)
        return re.findall(pattern, p[1]) if len(p) == 2 else re.findall(pattern, v)[:1]
    if re.match(r'(discards|mills)', v): return re.findall(pattern, v)
    return []

def new_game(n):
    return dict(number=n, result=None, on_play=None, my_hand=None, opp_hand=None, turns=0,
                last_turn_player=None, last_turn_my_activations=[],
                my_cards=collections.Counter(), opp_cards=collections.Counter(), my_catids={})

def parse_match(path, me):
    ev = read_dat(path)
    if not ev: return None
    msgs = [m.replace('@P', '') for _, _, m in ev]
    players = []
    for m in msgs:
        mm = re.match(r'(.+?) rolled a', m) or re.match(r'(.+?) joined the game', m)
        if mm and mm.group(1) not in players: players.append(mm.group(1))
    for m in msgs:  # catch names with spaces / missing rolls
        mm = re.match(r'(.+?) (?:wins the game|has conceded|begins the game|chooses to play)', m)
        if mm and mm.group(1) not in players: players.append(mm.group(1))
    opps = [p for p in players if p != me]
    opp = opps[0] if opps else ''
    games = []; g = new_game(1)
    def has_content(g): return g['my_hand'] is not None or g['my_cards'] or g['opp_cards']
    for raw, m in zip((x[2] for x in ev), msgs):
        mm = re.match(r'(.+?) chooses to play first', m)
        if mm:
            if has_content(g): games.append(g); g = new_game(len(games) + 1)
            g['on_play'] = mm.group(1) == me
        mm = re.match(r'(.+?) (?:puts .* and )?begins the game with (\w+) cards? in hand', m)
        if mm and mm.group(2) in NUM:
            g['my_hand' if mm.group(1) == me else 'opp_hand'] = NUM[mm.group(2)]
        mm = re.match(r'Turn (\d+): (.+)$', m)
        if mm:
            g['turns'] = int(mm.group(1)); g['last_turn_player'] = mm.group(2).strip(); g['last_turn_my_activations'] = []
        if m.startswith(me + ' activates an ability of '):
            v = m[len(me)+1:]
            src = re.findall(C, v)[:1]
            tg = re.findall(C, v.split(' targeting ', 1)[1]) if ' targeting ' in v else []
            if src: g['last_turn_my_activations'].append([src[0], tg])
        if m.startswith(me + ' '):
            v = m[len(me)+1:]; g['my_cards'].update(cards_in(v))
            for name, cid in cards_in(raw.replace('@P', '')[len(me)+1:], CID):
                g['my_catids'].setdefault(name, set()).add(cid)
            mm = re.match(r'is being attacked by (.*)', v)
            if mm: g['opp_cards'].update(re.findall(C, mm.group(1)))
        elif m.startswith(me + "'s ") and 'is being attacked by' in m:
            g['opp_cards'].update(re.findall(C, m.split('is being attacked by', 1)[1]))
        elif opp and m.startswith(opp + ' '):
            g['opp_cards'].update(cards_in(m[len(opp)+1:]))
        if m.endswith(' wins the game.'):
            g['result'] = 'W' if m.startswith(me + ' ') else 'L'
            games.append(g); g = new_game(len(games) + 1)
    if has_content(g): games.append(g)
    mine, theirs = collections.Counter(), collections.Counter()
    for x in games:
        mine.update(x['my_cards']); theirs.update(x['opp_cards'])
        x['my_cards'] = sorted(x['my_cards']); x['opp_cards'] = sorted(x['opp_cards'])
        x['my_catids'] = {k: sorted(v) for k, v in x['my_catids'].items()}
    gw = sum(1 for x in games if x['result'] == 'W'); gl = sum(1 for x in games if x['result'] == 'L')
    fin = [m for m in msgs if 'wins the match' in m]
    res = ('W' if fin[-1].startswith(me + ' ') else 'L') if fin else 'unfinished'
    return dict(id=os.path.basename(path)[len('Match_GameLog_'):-4], start=ev[0][0].isoformat(timespec='minutes'),
                opponent=opp, result=res, games_score=f'{gw}-{gl}', games=games,
                my_cards=sorted(mine), opp_cards=sorted(theirs))

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    if '--me' not in sys.argv: sys.exit('Pass --me <YOUR_MTGO_USERNAME> (your Magic Online screen name).')
    me = sys.argv[sys.argv.index('--me')+1]
    rows = [r for f in glob.glob(os.path.join(src, '**', 'Match_GameLog_*.dat'), recursive=True) if (r := parse_match(f, me))]
    rows.sort(key=lambda r: r['start'])
    json.dump(rows, open(out, 'w'), indent=1, ensure_ascii=False)
    print(len(rows), 'matches,', sum(len(r['games']) for r in rows), 'games ->', out)
