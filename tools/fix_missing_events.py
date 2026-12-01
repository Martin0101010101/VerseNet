"""
Add the 21 events that a later version of the source added without changing any existing
event: the middle of the Gospels, from Peter's confession to the Feast of Tabernacles.

What was found (2026-11-30, round 8, opening Matthew 27:35 as a first-time reader):
    "And they crucified him" showed no Jesus, no Golgotha and no event, only six verses.
    Counted by book, chapters with no event at all: Matthew 15-28, Mark 7-16, Luke 10-24,
    John 7-21, all of Esther.
    The events come from the Theographic Bible Metadata by Robert Rouse
    (github.com/robertrouse/theographic-bible-metadata, json/events.json), the data behind
    viz.bible. Every version of that file was compared with the database by record id:
    the database is exactly the version of 2023-12-15 (395 events, no difference at all).
    It was not a broken import. The author has added events since, in story order:
        2024-03-26   402 events   the 395 unchanged
        2025-04-26   416 events   the 395 unchanged          <- this script
        2025-04-29   418 events   existing events change ("Acts date shift, minus 3 years")
        2026-11-28   501 events   220 differences in the 395; the Last Supper, the
                                  crucifixion and the resurrection exist only from here
    Martin chose to take only what changes nothing that is already there (the version of
    2025-04-26). Moving to the latest version is a larger decision: see docs/devlog.md.

What this does:
    1. reads the source file at a fixed version (SOURCE_URL below), so a later change
       upstream cannot change what this script adds;
    2. checks that every event already in the database is identical in that version:
       title, dates, length, and the number of verses, participants and larger events
       (STOP if any differs, because then the new events would be mixed with old ones);
    3. adds each missing event the same way the original import did:
         (:Event {id, title, startDate, duration, sortKey})
         (verse)-[:DESCRIBES]->(event)            from the source's "verses"
         (person)-[:PARTICIPATED_IN]->(event)     from "participants"
         (event)-[:PART_OF]->(larger event)       from "partOf"
       Every verse, person and larger event it links to must already exist, or nothing is done.

By default nothing is changed: the script only prints what it would do.
Before applying, it saves the ids of the events it adds to
tools/fix_missing_events_backup_<db>.json (enough to remove them again).
Safe to run again: once done it reports "nothing to fix".

Usage, from the project root with .venv active:
    python tools/fix_missing_events.py                  # preview, local database (.env)
    python tools/fix_missing_events.py --apply          # fix the local database
    python tools/fix_missing_events.py --aura           # preview, AuraDB (.env.aura)
    python tools/fix_missing_events.py --aura --apply   # fix AuraDB
    python tools/fix_missing_events.py --source events.json   # use a saved copy of the file
"""
import argparse
import json
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's and GitHub's certificates on Windows)

ROOT = Path(__file__).resolve().parents[1]

# The last version of the source that leaves the 395 existing events unchanged (2025-04-26).
SOURCE_COMMIT = 'b37e612b44e97c94501d3bd50e193103d09305cb'
SOURCE_URL = ('https://raw.githubusercontent.com/robertrouse/theographic-bible-metadata/'
              f'{SOURCE_COMMIT}/json/events.json')


def read_env(path: Path) -> dict:
    if not path.exists():
        sys.exit(f'Missing {path.name}.')
    env = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def connect(env_file: str):
    env = read_env(ROOT / env_file)
    driver = GraphDatabase.driver(env['NEO4J_URI'], auth=(env['NEO4J_USERNAME'], env['NEO4J_PASSWORD']))
    driver.verify_connectivity()
    return driver, env.get('NEO4J_DATABASE') or None


def load_source(path: str | None) -> list[dict]:
    if path:
        raw = json.loads(Path(path).read_text(encoding='utf-8'))
    else:
        with urllib.request.urlopen(SOURCE_URL, timeout=60) as response:
            raw = json.loads(response.read().decode('utf-8'))
    events = []
    for record in raw:
        f = record['fields']
        events.append({
            'id': record['id'], 'eventID': int(f['eventID']), 'title': f['title'],
            'startDate': str(f['startDate']), 'duration': str(f['duration']), 'sortKey': float(f['sortKey']),
            'verses': sorted(set(f.get('verses', []))), 'participants': sorted(set(f.get('participants', []))),
            'partOf': sorted(set(f.get('partOf', []))),
        })
    return events


def database_events(driver, db) -> dict:
    rows = driver.execute_query(
        "MATCH (e:Event) RETURN e.id AS id, e.title AS title, e.startDate AS startDate, "
        "e.duration AS duration, e.sortKey AS sortKey, "
        "COUNT { (:Verse)-[:DESCRIBES]->(e) } AS verses, "
        "COUNT { (:Person)-[:PARTICIPATED_IN]->(e) } AS participants, "
        "COUNT { (e)-[:PART_OF]->(:Event) } AS partOf", database_=db).records
    return {r['id']: dict(r) for r in rows}


def check_mapping(source: list[dict], present: dict) -> tuple[list[str], list[str]]:
    """Compare the events already in the database with the source. (problems, renamed)."""
    problems, renamed = [], []
    by_id = {e['id']: e for e in source}
    for event_id, row in present.items():
        e = by_id.get(event_id)
        if e is None:
            problems.append(f'event {row["title"]!r} ({event_id}) is in the database but not in the source')
            continue
        if row['title'] != e['title']:
            renamed.append(f'{row["title"]!r} is {e["title"]!r} in the source')
        for key in ('startDate', 'duration'):
            if str(row[key]) != e[key]:
                problems.append(f'{row["title"]!r}: {key} {row[key]!r} here, {e[key]!r} in the source')
        if abs(float(row['sortKey']) - e['sortKey']) > 1e-9:
            problems.append(f'{row["title"]!r}: sortKey differs')
        for key in ('verses', 'participants', 'partOf'):
            if row[key] != len(e[key]):
                problems.append(f'{row["title"]!r}: {row[key]} {key} here, {len(e[key])} in the source')
    return problems, renamed


def find(driver, db, source: list[dict]):
    """(events to add, problems, renamed, how the present events compare)."""
    present = database_events(driver, db)
    problems, renamed = check_mapping(source, present)
    missing = [e for e in source if e['id'] not in present]
    if not missing:
        return [], problems, renamed, present

    titles = Counter(r['title'] for r in present.values()) + Counter(e['title'] for e in missing)
    for e in missing:
        if titles[e['title']] > 1:
            problems.append(f'the title {e["title"]!r} would be used by two events (the API finds events by title)')

    verse_ids = sorted({v for e in missing for v in e['verses']})
    person_ids = sorted({p for e in missing for p in e['participants']})
    found_v = {r['id'] for r in driver.execute_query(
        "UNWIND $ids AS i MATCH (v:Verse {id: i}) RETURN v.id AS id", {'ids': verse_ids}, database_=db).records}
    found_p = {r['id'] for r in driver.execute_query(
        "UNWIND $ids AS i MATCH (p:Person {id: i}) RETURN p.id AS id", {'ids': person_ids}, database_=db).records}
    if len(found_v) != len(verse_ids):
        problems.append(f'{len(verse_ids) - len(found_v)} of the verses these events describe are not in the database')
    if len(found_p) != len(person_ids):
        problems.append(f'{len(person_ids) - len(found_p)} of their participants are not in the database')
    known = set(present) | {e['id'] for e in missing}
    lost = [p for e in missing for p in e['partOf'] if p not in known]
    if lost:
        problems.append(f'{len(lost)} larger events they belong to exist nowhere')
    return missing, problems, renamed, present


def osis_of(driver, db, verse_ids: list[str]) -> dict:
    rows = driver.execute_query("UNWIND $ids AS i MATCH (v:Verse {id: i}) RETURN v.id AS id, v.osisRef AS osis",
                                {'ids': verse_ids}, database_=db).records
    return {r['id']: r['osis'] for r in rows}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--aura', action='store_true', help='AuraDB (.env.aura) instead of the local database')
    ap.add_argument('--apply', action='store_true', help='make the changes (default: preview only)')
    ap.add_argument('--source', help='a saved copy of events.json instead of downloading it')
    args = ap.parse_args()

    name, env_file = ('AuraDB', '.env.aura') if args.aura else ('local', '.env')
    print(f'{name}:')
    source = load_source(args.source)
    print(f'  source: {len(source)} events (Theographic, commit {SOURCE_COMMIT[:7]})')
    driver, db = connect(env_file)
    with driver:
        missing, problems, renamed, present = find(driver, db, source)
        print(f'  database: {len(present)} events; the source agrees on every one of them'
              if not problems else f'  database: {len(present)} events')
        for line in renamed:
            print(f'    note, not changed: {line}')
        for problem in problems:
            print(f'  STOP: {problem}')
        if problems:
            sys.exit(1)
        if not missing:
            print('  nothing to fix: every event of the source is in the database.')
            return

        ids = sorted(e['eventID'] for e in missing)
        n_desc = sum(len(e['verses']) for e in missing)
        n_part = sum(len(e['participants']) for e in missing)
        n_of = sum(len(e['partOf']) for e in missing)
        print(f'  {len(missing)} events to add (eventID {ids[0]} to {ids[-1]}), with {n_desc} DESCRIBES, '
              f'{n_part} PARTICIPATED_IN and {n_of} PART_OF relationships')
        osis = osis_of(driver, db, sorted({v for e in missing for v in e['verses']}))
        books = Counter(o.split('.')[0] for o in osis.values())
        print(f'  {len(osis)} verses gain an event: ' + ', '.join(f'{b} {n}' for b, n in books.most_common()))
        for e in sorted(missing, key=lambda e: e['sortKey']):
            refs = sorted((osis[v] for v in e['verses']), key=lambda o: [int(x) if x.isdigit() else x for x in o.split('.')])
            print(f'    {e["startDate"]:>11}  {e["title"]}  ({len(e["verses"])} verses from {refs[0] if refs else "-"}, '
                  f'{len(e["participants"])} {"person" if len(e["participants"]) == 1 else "people"})')

        if not args.apply:
            print('  preview only. Run again with --apply to make the changes.')
            return

        backup = Path(__file__).with_name(f'fix_missing_events_backup_{name.lower()}.json')
        backup.write_text(json.dumps({'sourceCommit': SOURCE_COMMIT, 'eventsAdded': [
            {'id': e['id'], 'eventID': e['eventID'], 'title': e['title']} for e in missing]},
            indent=1, ensure_ascii=True), encoding='utf-8')
        print(f'  backup written: {backup.name} (the ids of the events added; to undo, DETACH DELETE them)')

        rows = [{k: e[k] for k in ('id', 'title', 'startDate', 'duration', 'sortKey', 'verses', 'participants', 'partOf')}
                for e in missing]
        with driver.session(database=db) as session:
            def work(tx):
                made = tx.run(
                    "UNWIND $rows AS r MERGE (e:Event {id: r.id}) "
                    "ON CREATE SET e.title = r.title, e.startDate = r.startDate, e.duration = r.duration, "
                    "e.sortKey = r.sortKey RETURN count(e) AS n", {'rows': rows}).single()['n']
                desc = tx.run(
                    "UNWIND $rows AS r MATCH (e:Event {id: r.id}) UNWIND r.verses AS vid "
                    "MATCH (v:Verse {id: vid}) MERGE (v)-[:DESCRIBES]->(e) RETURN count(*) AS n",
                    {'rows': rows}).single()['n']
                part = tx.run(
                    "UNWIND $rows AS r MATCH (e:Event {id: r.id}) UNWIND r.participants AS pid "
                    "MATCH (p:Person {id: pid}) MERGE (p)-[:PARTICIPATED_IN]->(e) RETURN count(*) AS n",
                    {'rows': rows}).single()['n']
                of = tx.run(
                    "UNWIND $rows AS r MATCH (e:Event {id: r.id}) UNWIND r.partOf AS parent "
                    "MATCH (x:Event {id: parent}) MERGE (e)-[:PART_OF]->(x) RETURN count(*) AS n",
                    {'rows': rows}).single()['n']
                return made, desc, part, of
            made, desc, part, of = session.execute_write(work)
        print(f'  added {made} events, {desc} DESCRIBES, {part} PARTICIPATED_IN, {of} PART_OF')

        left, problems_after, _, present_after = find(driver, db, source)
        ok = (not left and not problems_after and len(present_after) == len(source)
              and (made, desc, part, of) == (len(missing), n_desc, n_part, n_of))
        print('  RESULT: ' + (f'all checks passed, the database now has all {len(source)} events and agrees '
                              'with the source on every one' if ok
                              else f'CHECKS FAILED - {len(left)} events still missing; ' + '; '.join(problems_after[:5])))
        if not ok:
            sys.exit(1)


if __name__ == '__main__':
    main()
