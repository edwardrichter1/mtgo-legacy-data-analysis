---
name: mtgo-legacy-opponent-classifier
description: Parse Magic Online (MTGO) game logs and classify each opponent's Legacy deck archetype, with match results, event type (league or challenge) and win rates by matchup.
---

# MTGO Legacy opponent classifier

Use this skill when someone shares MTGO data (a zip of their AppFiles folder, or `Match_GameLog_*.dat` files) and wants to know which Legacy decks they played against, their record, or how a matchup is going. The archetype rules cover Legacy only.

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
- `grouping *.xml`: saved decks. Cards appear only as CatIds; turning those into names needs the client card database (`Data\CardDataSource` in the install folder), which isn't in AppFiles.

The logs only show public information. Hidden cards, such as the contents of a Doomsday pile, appear only when something reveals them.

## Steps

Unzip into its own empty folder and run the scripts from this skill folder, using `python3 -I`.

1. **Parse:** `python3 -I scripts/parse_logs.py <unzipped folder> matches.json --me <YOUR_MTGO_USERNAME>`
   Each match gets a start time (the PC's local time), opponent, result (W, L or unfinished), game score, the user's cards and the opponent's cards.
2. **Classify:** `python3 -I scripts/classify.py matches.json classified.json`
   - This adds the archetype, a confidence level and the evidence cards.
   - Pass `--cardinfo cardinfo.json` if a card database is available. It maps each card name to `{color, creature, land}` and enables the mono-white creature check. Without it, colors are inferred from lands.
   - The same rules classify the user's own deck: run them on `my_cards` the same way.
3. **Events:** `python3 -I scripts/event_history.py <folder>/mtgo_game_history`
   - Challenges show up as a name like "Legacy Challenge 16", with `Tournament:<id> Round:<n>` tags followed by the opponents in round order.
   - Leagues show up as "Play up to 5 rounds with your Legacy deck". A league covers up to five consecutive matches, so group them by order and time.
   - Say when an event grouping is inferred from order rather than read directly from the file.
4. **Filter to Legacy.** Drop matches where neither player's cards fit a Legacy archetype. Drafts and other formats can turn up in the same folder.

## How classification works (`scripts/rules.json`)

Each archetype has three card lists: defining cards (10 points, settle the call), strong signals (3 points) and supporting cards (1 point).
- **Certain:** a defining card from a combo archetype that comes before `combo_cutoff` in `priority`. For example, Omniscience means Omni-Tell, Aluren or Acererak means Aluren Tell, and Sneak Attack means Sneak and Show. When two of these show up, priority decides; Aluren beats Omniscience.
- **Likely or Probable:** a defining card from a fair deck, like Nethergoyf or Barrowgoyf for Dimir Tempo, Delver for Izzet Delver, or Ocelot Pride for Energy. It's Likely when the score is 13 or more and no rival archetype has a defining card.
- **Guess:** the call relies on colors. Mono-white with creatures means Death and Taxes, blue-black with Bowmasters, Tamiyo or Daze means Dimir Tempo, and red-blue with Bolt or Daze means Izzet Delver. A black-red "Izzet Delver" gets relabeled Rakdos Tempo.
- **Unknown:** the opponent showed too little to call.

The archetype names follow MTGGoldfish's Legacy metagame page (https://www.mtggoldfish.com/metagame/legacy). Re-check that page when the metagame shifts.

## Updating the rules

Users correct calls by stating a rule, for example "Omniscience always means Omni-Tell." To apply one:
- Edit `scripts/rules.json`: add the card to the right archetype list, add a new archetype (and put it in `priority`), or reorder `priority`.
- Rerun classify and spot-check the matches that changed.
- Add a line to the change log below.

### Change log
- 2026-10: Built from MTGGoldfish's Legacy metagame. Omniscience → Omni-Tell; Aluren or Acererak → Aluren Tell, which wins over Omni-Tell; mono-white creatures → Death and Taxes; energy creatures → Energy. Shuko moved to Nadu/Cephalid. Death's Shadow added; Cori-Steel Cutter folded into Izzet Delver. Hedge Maze and Stock Up added as Sneak and Show support. Rakdos Tempo relabel added.
- 2026-12: Removed Nadu / Cradle Control (Nadu is banned in Legacy); added Maverick (Lavinia, Collector Ouphe, GSZ, Karakas, Noble Hierarch). Added Infect (Glistener Elf, Blighted Agent, Inkmoth Nexus). Added Formidable Speaker as an Aluren Tell signal.

## Reporting

- Lead with the overall record, then a matchup table with archetype, matches, record and win %.
- Point out small samples.
- Show the confidence level, so readers can tell which calls are guesses.
