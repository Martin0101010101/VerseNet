# Tools

The scripts in `tools/`: what each one is for, and the order to run them in when the database is built again. The [dev log](devlog.md) tells how each came about; this page is the place to look one up.

All of them are run from the project root with `.venv` active, for example `python tools/check_all.py`.

## What each script is for

### Checking (these change nothing)

| Script | What it does | When to use it |
|---|---|---|
| `check_all.py` | Asks the API for the focus graph of every person, place and event a reader can select (and, with `--verses`, every verse), and counts. It also asks for the verse list behind every "Named in N verses", and searches for the name of every person and place. Fails on things that are always wrong: a name that opens "not found", an empty graph, a node shown twice, an event "before" that is later, a list whose length is not the number shown, a person or place that a search for its own name does not find | After changing any rule in `focus.py`, after repairing data, and before telling anyone a change is done. `--online` checks the deployed site |
| `check_aura.py` | Finds out why a connection to AuraDB fails: prints the real error and who issued the server's certificate | When a script says "Unable to retrieve routing information" |

`check_all.py` needs only Python and a running API; it uses no database password. Locally it takes about two minutes, online about twenty-five (`--no-search` leaves out the searches).

### Repairing the data

The base data set arrived with five faults. Each script repairs one. All five work the same way:

- **Preview by default.** Without `--apply` a script only prints what it would do.
- **Backup first.** With `--apply` it writes what it is about to change to a `.json` file in `tools/` (kept on this computer, not in the repository).
- **Safe to run twice.** Once the repair is done it reports that there is nothing to do.
- **Local or online.** Add `--aura` to work on AuraDB instead of the local database.

| Script | The fault | What it repairs | Size |
|---|---|---|---|
| `fix_death_places.py` | Every death place was a copy of the birth place (Moses "died in Egypt"); the real ones were stored in empty `Year` nodes | Restores the real death places and removes the wrong edges and the empty nodes | 45 restored, 73 wrong edges and 16 empty nodes removed |
| `fix_broken_spaces.py` | A broken space character in text ("1?Samuel") | Replaces it with a normal space | 105 characters in 25 descriptions |
| `fix_dead_links.py` | Four names in the verse text link to a misspelled node id, so selecting them gave "not found" | Corrects the link in the text and adds the relationship | 14 verses |
| `fix_possessive_places.py` | Five places written with 's ("Jerusalem's", "Egypt's", "Zion's", "Samaria's", "Ashdod's") are nodes of their own, so selecting "Jerusalem's" in Isaiah 62:1 opened a place named in one verse, not Jerusalem | Points the link in the text at the real place, adds the relationship where it is missing, deletes the extra node | 7 links, 2 relationships, 5 nodes |
| `fix_missing_mentions.py` | The import linked only the first 1,000 places to their verses, so Zion, Samaria, Sodom, Rome and 269 others had none | Adds every `MENTIONS` relationship that the links in the verse text imply | 1,280 relationships, 273 places |

### Setting up and going online

| Script | What it does | When to use it |
|---|---|---|
| `search_indexes.py` | Creates the two full-text indexes that search uses. Changes no data | Once on a new database. `--aura` or `--both` for the online one |
| `migrate_to_aura.py` | Copies the local graph to AuraDB, creates the indexes there and verifies every count. Leaves out cross-references with fewer than 3 votes, because AuraDB Free allows 400,000 relationships and the full graph has more | To put a rebuilt or repaired local database online in one step. `--dry-run` only counts, `--verify` only compares |
| `fix_missing_events.py` | Adds the 21 events that the source (Theographic) added between its version of 2023-12-15, which the database was built from, and that of 2025-04-26, the last that changes no existing event. First checks that every event already in the database is identical in that version, and stops if not | Once on a database built from the base data; `--aura` for the online one. A preview by default, `--apply` to change. Not a repair of a fault: see the 2026-11-30 dev log |
| `change_aura_password.py` | Changes the password of the AuraDB database user and writes the new one into `.env.aura` and `cloudrun.env.yaml`. Asks for it without showing it; never prints it. The Aura console has no button for this, and its Query tab is refused | When the password must change. Without `--apply` it only connects and says which user it is. Deploy afterwards, or the site cannot reach the database |
| `build_dictionary_data.py` | Builds the data file of the older stand-alone dictionary page from the source files | Only if that page's source data changes |

The scripts that clean and import the cross-references are a separate pipeline, described in [Cross-references](data/cross-references.md).

## Building the database again

A database imported afresh from the base data has all five faults again. Run the repairs in this order on the **local** database, each first without `--apply` to see what it will do:

```powershell
python tools/fix_death_places.py --apply
python tools/fix_broken_spaces.py --apply
python tools/fix_dead_links.py --apply
python tools/fix_possessive_places.py --apply
python tools/fix_missing_mentions.py --apply
python tools/fix_missing_events.py --apply
python tools/search_indexes.py
```

`fix_dead_links.py` comes before `fix_missing_mentions.py` so that the corrected names are covered when the missing relationships are added. `fix_missing_events.py` is not a repair: it brings the events up to the source's version of 2025-04-26 (21 more), and stops if the base data is not the version of 2023-12-15. The other steps do not depend on each other.

Then check, with the API running locally:

```powershell
python -m unittest discover -s tests -t .
python tools/check_all.py
```

Both should pass. Then put it online and check that too:

```powershell
python tools/migrate_to_aura.py --reset
python tools/check_all.py --online
```

`--reset` empties the online database before copying, so run it only when the local database is the one to keep. Deploying the API itself is described in [Deployment](guide/deployment.md).

## Repairing only the online database

To apply one repair to AuraDB without copying everything, run that script with `--aura`, preview first:

```powershell
python tools/fix_dead_links.py --aura
python tools/fix_dead_links.py --aura --apply
```

If the connection fails with "No read service currently available", wait a minute and try again; if the instance shows as paused in the Aura console, resume it first.
