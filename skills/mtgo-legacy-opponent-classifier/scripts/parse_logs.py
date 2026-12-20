"""Parse MTGO Match_GameLog_*.dat files into matches.json.
Usage: python3 -I parse_logs.py <AppFiles folder> <out.json> --me <YOUR_MTGO_USERNAME>
Each match: id, start (local time), opponent, result W/L/T/unfinished, game score,
my cards seen, opponent cards seen (cast, played, cycled, activated, discarded,
milled, revealed from hand, attacked with)."""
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
def cards_in(v):
    """Cards revealed by one event (text after the player's name)."""
    if re.match(r'(casts|plays|cycles|activates an ability of|puts @)', v): return re.findall(C, v)[:1]
    if v.startswith('reveals'):
        p = re.split(r'@\]: |ability: |, containing ', v, maxsplit=1)
        return re.findall(C, p[1]) if len(p) == 2 else re.findall(C, v)[:1]
    if re.match(r'(discards|mills)', v): return re.findall(C, v)
    return []

def parse_match(path, me):
    ev = read_dat(path)
    if not ev: return None
    msgs = [m.replace('@P', '') for _, _, m in ev]
    players = []
    for m in msgs:
        mm = re.match(r'(.+?) rolled a', m) or re.match(r'(.+?) joined the game', m)
        if mm and mm.group(1) not in players: players.append(mm.group(1))
    for m in msgs:  # catch names with spaces / missing rolls
        mm = re.match(r'(.+?) (?:wins the game|has conceded)', m)
        if mm and mm.group(1) not in players: players.append(mm.group(1))
    opps = [p for p in players if p != me]
    opp = opps[0] if opps else ''
    mine, theirs = collections.Counter(), collections.Counter()
    for m in msgs:
        if m.startswith(me + ' '):
            v = m[len(me)+1:]; mine.update(cards_in(v))
            mm = re.match(r'is being attacked by (.*)', v)
            if mm: theirs.update(re.findall(C, mm.group(1)))
        elif m.startswith(me + "'s ") and 'is being attacked by' in m:
            theirs.update(re.findall(C, m.split('is being attacked by', 1)[1]))
        elif opp and m.startswith(opp + ' '):
            theirs.update(cards_in(m[len(opp)+1:]))
    gw = sum(1 for m in msgs if m == me + ' wins the game.')
    gl = sum(1 for m in msgs if m.endswith(' wins the game.') and not m.startswith(me + ' '))
    fin = [m for m in msgs if 'wins the match' in m]
    res = ('W' if fin[-1].startswith(me + ' ') else 'L') if fin else 'unfinished'
    return dict(id=os.path.basename(path)[len('Match_GameLog_'):-4], start=ev[0][0].isoformat(timespec='minutes'),
                opponent=opp, result=res, games=f'{gw}-{gl}', my_cards=sorted(mine), opp_cards=sorted(theirs))

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    if '--me' not in sys.argv: sys.exit('Pass --me <YOUR_MTGO_USERNAME> (your Magic Online screen name).')
    me = sys.argv[sys.argv.index('--me')+1]
    rows = [r for f in glob.glob(os.path.join(src, '**', 'Match_GameLog_*.dat'), recursive=True) if (r := parse_match(f, me))]
    rows.sort(key=lambda r: r['start'])
    json.dump(rows, open(out, 'w'), indent=1, ensure_ascii=False)
    print(len(rows), 'matches ->', out)
