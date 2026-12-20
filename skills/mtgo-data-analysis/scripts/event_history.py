"""Pull event info (leagues, challenges, drafts) out of mtgo_game_history.
Usage: python3 -I event_history.py <path to mtgo_game_history>
The file is a .NET BinaryFormatter blob; this reads its strings in order.
Prints event descriptions, 'Tournament:ID Round:N' tags, and opponents in order.
Challenges have a name like 'Legacy Challenge 16' and Tournament/Round tags; each
league is described 'Play up to 5 rounds with your <Format> deck' and covers up to
5 consecutive matches. Line these up with matches.json by opponent name and order."""
import sys, re
b = open(sys.argv[1], 'rb').read()
for s in re.findall(rb'[\x20-\x7e]{4,}', b):
    t = s.decode()
    if t.startswith(('WotC.', 'System.', '_')) or t in ('value__',): continue
    if 'Treasure Chest' in t: t = re.sub(r'\s*\[a:url.*', '', t)
    print(t)
