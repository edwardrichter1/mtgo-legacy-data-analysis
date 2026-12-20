---
name: mtgo-data-analysis
description: Analyze Magic Online (MTGO) game logs in any format (rules for Legacy and Premodern) - detect each match's format, classify opponent and own archetypes, and report results, matchups, mulligans, play/draw and sideboard cards in an extensible HTML dashboard.
---

# MTGO data analysis

Use this skill when someone shares MTGO data (a zip of their AppFiles folder, or `Match_GameLog_*.dat` files) and wants to know what they played against, their record, or how a matchup, deck or format is going.

Archetype rules are per format, in `scripts/rules/<format>.json`. There are rules for **Legacy** and **Premodern** so far. Other formats are still parsed, reported and charted, but their archetypes show as "Unclassified" until a rules file exists (see "Adding a format").

Before parsing, ask for the user's **MTGO username**. The scripts need it (`--me <YOUR_MTGO_USERNAME>`) to tell the user's plays from the opponent's.

## Where the data lives (Windows)

MTGO is a ClickOnce app, so its data sits in randomly named folders:

```
%LOCALAPPDATA%\Apps\2.0\Data\<RANDOM_1>\<RANDOM_2>\mtgo..tion_<HASH>\Data\AppFiles\<USER_FOLDER_ID>\
```

- `<RANDOM_1>` and `<RANDOM_2>` are random folder names, like `ABCD1234.XYZ`.
- `<HASH>` is a long string that begins with the app ID and version.
- `<USER_FOLDER_ID>` is a 32-character hex folder, one per MTGO account.

To find it, paste `%LOCALAPPDATA%\Apps\2.0` into File Explorer's address bar and search for `Match_GameLog`. The folder holding those files is the one you want. MTGO updates can rename the random folders, so search again if a saved path stops working. Ask the user to zip that folder and attach it.

What's in the folder:
- `Match_GameLog_<id>.dat`: one file per match with the play-by-play. This is the main source.
- `Match_GameChat_<id>.dat`: the in-game chat for the same match. It's often empty.
- `mtgo_game_history`: event info (league or challenge, tournament rounds, opponents).
- `grouping *.xml`: saved decks, including sideboards. Cards appear only as catalog IDs, which the game logs don't use. Naming them needs MTGO's card database.

The card database is the **CardDataSource** folder, one level up from AppFiles: `...\mtgo..tion_<HASH>\Data\CardDataSource`. It lists every card on MTGO, so it only needs re-zipping after an MTGO update. Ask for it when the user wants deck or sideboard stats.

The logs only show public information. Hidden cards, such as the contents of a Doomsday pile, appear only when something reveals them.

## Steps

Unzip each archive into its own empty folder and run the scripts from this skill folder, using `python3 -I`.

1. **Parse:** `python3 -I scripts/parse_logs.py <unzipped folder> matches.json --me <YOUR_MTGO_USERNAME>`
   - Each match gets a start time (the PC's local time), opponent, result (W, L or unfinished), game score, the user's cards and the opponent's cards.
   - Each match also gets a `games` list. Every game records its result, `on_play` (from "X chooses to play first"), the hand sizes both players kept (from "begins the game with N cards"), `turns` (the last turn number reached), `last_turn_my_activations` (every ability the user activated on the game's last turn, as source card plus targets), and the cards seen that game.
2. **Classify:** `python3 -I scripts/classify.py matches.json classified.json --appfiles <folder> --carddb <CardDataSource folder>`
   - Each match first gets a `format`: the format of the user's saved deck that best fits the cards they showed. `rules/formats.json` maps MTGO format codes to rules files. Formats that share a card pool share a file, so Hula Hoop (`CHULAHOOP`), which MTGO has used as a name for Premodern, counts as Premodern.
   - Without the card database, pass `--format legacy` (or another format) to set one format for every match.
   - Then each match gets the opponent's archetype (`arch`), a confidence level, the evidence cards, and `my_arch`, the user's own deck named by the same rules.
   - Pass `--cardinfo cardinfo.json` to enable color/creature checks such as mono-white creatures. Without it, colors are inferred from lands.
3. **Events:** `python3 -I scripts/event_history.py <folder>/mtgo_game_history`
   - Challenges show up as a name like "Legacy Challenge 16", with `Tournament:<id> Round:<n>` tags followed by the opponents in round order.
   - Leagues show up as "Play up to 5 rounds with your Legacy deck". A league covers up to five consecutive matches, so group them by order and time.
   - Say when an event grouping is inferred from order rather than read directly from the file.
4. **Report:** `python3 -I scripts/analyze.py classified.json --appfiles <folder> --carddb <CardDataSource folder> --format legacy|premodern|... [--since YYYY-MM-DD] [--deck NAME --combine] --out report.md`
   - This covers one format's record, matchups, mulligans, play/draw and sideboard cards. `--format` defaults to legacy.
   - With `--carddb`, each match is matched to the user's saved deck in that format that best fits the cards they showed. Matches with no matching deck are dropped.
   - Without `--carddb`, every match of that format in the date range is counted, and the deck and sideboard sections are skipped.
   - A saved deck file only keeps its latest version. When two lists differ by a few cards, matches split between them arbitrarily. Use `--combine` to treat every saved deck those matches used as one deck, and add `--deck <name part>` (by name) or `--deck-has CARD,CARD`, which keeps only matches whose best-fitting saved deck has those cards, so matches played with other variants (and their sideboards) drop out. Versions are weighted by matches played, so a card counts as a sideboard card only if it sat in the sideboard for at least as many matches as it was main-deck only.
   - To focus on one of the user's decks, filter with `--my-arch <name>` (the user's own archetype from classify), `--mine CARD,CARD` (they showed any of these), and `--not-mine CARD,CARD` (to drop a sister list). For example, Hermit Full English Breakfast is `--format premodern --deck-has "Hermit Druid,Survival of the Fittest" --not-mine "Phyrexian Dreadnought,Sutured Ghoul" --combine`, which excludes Angry Hermit. Filtering by saved deck works better than `--my-arch` there, because a game where Hermit Druid never showed can be named a different archetype. The Welder-Kappa Cam list is `--format legacy --my-arch Sewer-Cam --deck-has "Goblin Welder,Kappa Cannoneer" --combine`.

5. **Dashboard:** `python3 -I scripts/dashboard/build.py classified.json --appfiles <folder> --carddb <CardDataSource folder> --format <format> [--since ...] [--deck NAME --combine] [--events events.json] --title "..." --out dashboard.html`
   - The output is one self-contained HTML file that opens in any browser. Rebuild it from scratch whenever new data comes in.
   - In claude.ai, also build with `--fragment` and publish that file as an artifact, so the user gets a link. Republish to the same artifact URL on later updates; it's listed in their artifacts.
   - `--events` takes a JSON list like `[{"name": "Legacy Challenge, Dec 19", "start": "2026-12-19T21:00", "end": "2026-12-20T03:00"}]`, in the PC's local time. Build it from step 3's output. With `--events`, the Mulligans section also shows the mulligan rate by event.

## Growing the dashboard

- **Game length** (`panels/p45_game_length.py`): game win % by the turn the game ended (MTGO's turn count, both players' turns), with a dropdown to filter by opponent archetype. It uses the `filter_bar` block, which recomputes in the page, so reuse it for any "filter this chart by X" request.

- **Against hate cards** (`panels/p65_hate_cards.py`, configured in `dashboard/hate_cards.json`): for each of the user's decks listed there, it shows their record in games 2 and 3 where the opponent showed each tracked card, compared with all games 2 and 3. When the user names a card to track, add it to that deck's list.

- **How you win** (`panels/p35_win_types.py`, configured in `dashboard/win_types.json`): for each of the user's decks listed there, it splits won games into a combo win and the fallback (for example, beatdown). A win counts as the combo when the user activated a source card targeting a given card at least `min` times on the game's last turn. The Welder-Cam deck counts Goblin Welder activations that target Sewer-veillance Cam (at least 3, that is more than 2). Early concessions fall into the fallback. To cover another deck, add an entry keyed by its `my_arch`. A panel that returns no blocks is left off the dashboard.

The dashboard is meant to keep growing. When the user asks a new question about their data, answer it, and if it's something they'd want to keep seeing, add it as a panel.

- Every `scripts/dashboard/panels/p<NN>_<name>.py` file becomes a section, in name order. To add one, create a new file; `build.py` doesn't change. A panel that raises an error shows the traceback in its own section without breaking the rest.
- A panel defines `TITLE` and `build(ctx)`, which returns a list of blocks: `kpis`, `bar` (optionally horizontal or stacked), `line`, `table` (sortable) or `note`. The `build.py` docstring has the exact shapes.
- `ctx['matches']` is the match list after filtering, and each match has `games`, `format`, `arch`, `confidence`, `my_arch` and `deck`. `ctx['db']` is the card database, `ctx['events']` holds the event windows, and `panels/_common.py` has helpers (`rec`, `pct`, `fmt_rec`, `finished_games`, `by`, `event_of`) and colors (`WIN`, `LOSS`, `ACCENT`).
- If a new question needs data the parser doesn't capture yet, such as damage, turn counts or specific cards cast, extend `parse_logs.py` to record it per game first. Then add the panel.
- Rebuild, look at the result (for example with a Playwright screenshot), then commit the new panel to the repo with a line in the change log.
- Keep notes about samples honest: most matchups have only a few matches.

### What the report measures
- **Mulligans:** the user's mulligan rate, average hand size, and record by hand size kept (7, 6, 5). The rate is also split by deck and day, and compared with the opponents' mulligan rate as a baseline. To compare events (leagues vs. a challenge), slice by the event times from step 3.
- **Play/draw:** the record on the play vs. the draw, how often the user was on the play in game 1 (the die roll) vs. later games, and both splits by matchup.
- **Sideboard cards:** for each sideboard card, the games 2 and 3 where it showed up, the record in those games, and the matchups. Compare that against the deck's overall record in games 2 and 3.
  - MTGO doesn't log sideboarding, so a card sided in but never drawn is invisible. Describe this stat as "record when seen," not "record when brought in."
  - When a card is in both the main deck and the sideboard, sightings can't be told apart, and the report flags it.
  - A sideboard card seen in game 1 means the deck match is probably wrong.

## How classification works (`scripts/rules/<format>.json`)

Each archetype has three card lists: defining cards (10 points, settle the call), strong signals (3 points) and supporting cards (1 point).
- **Certain:** a defining card from a combo archetype that comes before `combo_cutoff` in `priority`. For example, Omniscience means Omni-Tell, Aluren or Acererak means Aluren Tell, and Sneak Attack means Sneak and Show. When two of these show up, priority decides; Aluren beats Omniscience.
- **Likely or Probable:** a defining card from a fair deck, like Nethergoyf or Barrowgoyf for Dimir Tempo, Delver for Izzet Delver, or Ocelot Pride for Energy. It's Likely when the score is 13 or more and no rival archetype has a defining card.
- **Guess:** the call relies on the file's `heuristics`, which match colors plus key cards. In Legacy, mono-white with creatures means Death and Taxes, blue-black with Bowmasters, Tamiyo or Daze means Dimir Tempo, and red-blue with Bolt or Daze means Izzet Delver. `relabel` renames an archetype by colors or cards: in Legacy it turns a black-red "Izzet Delver" into Rakdos Tempo, and in Premodern it turns Dimir Psychatog into Gro-A-Tog when the opponent shows green, white or red mana or cards like Swords to Plowshares, Quirion Dryad or Mox Diamond. A relabel entry takes `colors_lack`/`colors_have` (all must hold) and `colors_any`/`cards_any` (at least one must hit), and it applies to every call, whatever the confidence.
- **Unknown:** the opponent showed too little to call. **Unclassified:** the format has no rules file.

Each file also has an optional `fallback_cards` map, such as Show and Tell → "Show and Tell (variant unclear)" in Legacy.

Archetype names follow MTGGoldfish's metagame pages, such as https://www.mtggoldfish.com/metagame/legacy and https://www.mtggoldfish.com/metagame/premodern. Re-check them when the metagame shifts.

## Adding a format

- Fetch MTGGoldfish's full metagame page for the format (`/metagame/<format>/full#online`) to get archetype names and key cards.
- Pull the cards the user's opponents showed in that format from `classified.json`, so the rules cover what they actually faced.
- Write `scripts/rules/<format>.json` in the same shape as `legacy.json`: `archetypes`, `priority`, `combo_cutoff`, `heuristics`, `relabel`. If the format's MTGO code isn't in `formats.json`, add it.
- Rerun classify, spot-check a sample at each confidence level, and add a change log line.

## Updating the rules

Users correct calls by stating a rule, for example "Omniscience always means Omni-Tell." To apply one:
- Edit that format's `scripts/rules/<format>.json`: add the card to the right archetype list, add a new archetype (and put it in `priority`), or reorder `priority`.
- Rerun classify and spot-check the matches that changed.
- Add a line to the change log below.

### Change log
- 2026-10: (Legacy) Built from MTGGoldfish's Legacy metagame. Omniscience → Omni-Tell; Aluren or Acererak → Aluren Tell, which wins over Omni-Tell; mono-white creatures → Death and Taxes; energy creatures → Energy. Shuko moved to Nadu/Cephalid. Death's Shadow added; Cori-Steel Cutter folded into Izzet Delver. Hedge Maze and Stock Up added as Sneak and Show support. Rakdos Tempo relabel added.
- 2026-12: (Legacy) Removed Nadu / Cradle Control (Nadu is banned in Legacy); added Maverick (Lavinia, Collector Ouphe, GSZ, Karakas, Noble Hierarch). Added Infect (Glistener Elf, Blighted Agent, Inkmoth Nexus). Added Formidable Speaker as an Aluren Tell signal.
- 2026-12: Added `analyze.py`, covering mulligans, play/draw and sideboard cards seen. Deck and sideboard naming use the card database. `parse_logs.py` now records per-game data.
- 2026-12: (Legacy) Ninjas now settled by Ingenious Infiltrator or either Yuriko (Hope from the Shadows added); Spellstutter Sprite, Moon-Circuit Hacker and Changeling Outcast as strong signals.
- 2026-12: Added the Game length panel with an in-page opponent filter (new `filter_bar` block).
- 2026-12: Added the "Against hate cards" panel (games 2 and 3 vs. tracked opponent cards; Welder-Cam list starts with Leyline of the Void, Wrath of the Skies, Null Rod and common artifact hate).
- 2026-12: parse_logs records turns and last-turn activations; added the "How you win" panel (Welder-Cam combo vs. beatdown); empty panels are skipped.
- 2026-12: Dashboard: removed the mulligan-rate-by-day chart; mulligan rate by event shows only when `--events` is given.
- 2026-12: (Premodern) Psychatog split into Dimir Psychatog and Gro-A-Tog: Quirion Dryad settles Gro-A-Tog, and Psychatog decks showing non-Dimir mana (WRG lands, City of Brass, Mox Diamond, Swords) are relabeled Gro-A-Tog. Relabels now apply at every confidence level.
- 2026-12: Deck filters (`--my-arch`, `--mine`, `--not-mine`); `--combine` merges the decks the filtered matches actually used; chart animation off so every chart draws immediately. `--combine` weights versions by matches played; `--deck-has` limits the deck pool.
- 2026-12: Renamed to mtgo-data-analysis; rules split per format (`rules/legacy.json`, `rules/premodern.json`, `rules/formats.json`). Format is detected per match from saved decks; Hula Hoop maps to Premodern. Premodern rules built from MTGGoldfish's Premodern metagame and the user's opponents. Added `my_arch` and a "Your decks" dashboard panel.
- 2026-12: Added the panel-based HTML dashboard (`scripts/dashboard/`). Panels: overview, matchups, game 1 vs. games 2 and 3, mulligans (by hand size and by event), play/draw, sideboard cards, all matches.

## Reporting

- Lead with the overall record, then a matchup table with archetype, matches, record and win %.
- Point out small samples.
- Show the confidence level, so readers can tell which calls are guesses.
