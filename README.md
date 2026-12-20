# MTGO data analysis

Claude skills for analyzing your own Magic Online (MTGO) matches in any format. The skills read the game logs MTGO saves on your PC. Archetype rules exist for Legacy and Premodern so far, and more formats can be added.

## Skills

### `mtgo-data-analysis`

This skill parses MTGO's `Match_GameLog_*.dat` files, works out each match's format from your saved decks, and identifies which archetype each opponent (and you) were on. It gives you:

- Every match with the opponent, result and game score
- The opponent's archetype, a confidence level (Certain, Likely, Probable or Guess), and the cards behind the call
- Whether each match was part of a league or a challenge, read from `mtgo_game_history`
- Your win rates by matchup
- Mulligans: how often you mulliganed, the hand size you kept, and your record on seven vs. six vs. five, compared with your opponents
- Play/draw: your record on the play vs. on the draw, overall and by matchup
- A dashboard: one HTML file with charts for all of the above, rebuilt whenever you add data. Each section is a small panel file in `scripts/dashboard/panels/`, so you can add new analyses without touching the rest.
- Sideboard cards: for each card in your saved sideboard, the games 2 and 3 where it showed up and your record in them. MTGO doesn't log sideboarding, so this is your record when a card was seen, not when it was brought in.

The archetype rules live in [`scripts/rules/`](skills/mtgo-data-analysis/scripts/rules), one file per format: [`legacy.json`](skills/mtgo-data-analysis/scripts/rules/legacy.json) and [`premodern.json`](skills/mtgo-data-analysis/scripts/rules/premodern.json). [`formats.json`](skills/mtgo-data-analysis/scripts/rules/formats.json) maps MTGO's format codes to those files; MTGO's "Hula Hoop" counts as Premodern. Each archetype has three card lists: defining cards that settle the call, strong signals, and supporting cards. The names follow MTGGoldfish's metagame pages for [Legacy](https://www.mtggoldfish.com/metagame/legacy) and [Premodern](https://www.mtggoldfish.com/metagame/premodern). Formats without a rules file are still reported, with archetypes marked "Unclassified". Corrections and new formats are welcome; see the change log in [`SKILL.md`](skills/mtgo-data-analysis/SKILL.md).

## Finding your MTGO data (Windows)

1. Paste `%LOCALAPPDATA%\Apps\2.0` into File Explorer's address bar.
2. Search for `Match_GameLog`.
3. The folder that holds those files looks like this:
   ```
   ...\Apps\2.0\Data\<RANDOM_1>\<RANDOM_2>\mtgo..tion_<HASH>\Data\AppFiles\<USER_FOLDER_ID>\
   ```
4. Zip that folder.
5. For deck and sideboard stats, also zip the `CardDataSource` folder, one level up from AppFiles (`...\mtgo..tion_<HASH>\Data\CardDataSource`). It's MTGO's card database, used to turn the card IDs in your saved decks into names. It only changes when MTGO updates.

## Installing

**Claude Code:** clone this repo and copy (or symlink) the skill folder into your skills directory:
```bash
git clone https://github.com/edwardrichter1/mtgo-legacy-data-analysis
cp -r mtgo-legacy-data-analysis/skills/mtgo-data-analysis ~/.claude/skills/
```
If you symlink instead of copying, a `git pull` keeps the skill up to date.

**Claude app:** zip the `skills/mtgo-data-analysis` folder and upload it as a skill in Settings.

## Using the skill

Attach your zipped AppFiles folder and ask something like "What did I play against in my last league?" Claude will ask for your MTGO username, which it uses to tell your plays from your opponent's.

## Running the scripts yourself

The scripts need Python 3.8 or later and nothing else.

```bash
cd skills/mtgo-data-analysis
python3 scripts/parse_logs.py /path/to/AppFiles matches.json --me YOUR_MTGO_USERNAME
python3 scripts/classify.py matches.json classified.json \
    --appfiles /path/to/AppFiles --carddb /path/to/CardDataSource
python3 scripts/event_history.py /path/to/AppFiles/mtgo_game_history
python3 scripts/analyze.py classified.json --appfiles /path/to/AppFiles \
    --carddb /path/to/CardDataSource --format legacy --since 2026-12-01 --out report.md
python3 scripts/dashboard/build.py classified.json --appfiles /path/to/AppFiles \
    --carddb /path/to/CardDataSource --format premodern --out dashboard.html
```

To add a dashboard section, drop a `p<NN>_<name>.py` file into `scripts/dashboard/panels/` that defines `TITLE` and `build(ctx)`. The docstring in `build.py` lists the block types.

To treat every saved version of a deck as one deck, add `--deck <part of the deck name> --combine`.

## Limits

- The logs only show public information. Hidden cards appear only when something reveals them.
- League groupings are inferred from the order you played matches in. Challenges are labeled directly in the history file.
- MTGO updates can change the log format or the folder names.
