"""
Fold five places written with 's ("Jerusalem's") into the place they belong to.

What is wrong (found 2026-11-17 by searching for the name of every place):
    The base data has five places whose name is another place plus 's. Each is
    a node of its own, linked from 7 verses in all:

        the extra node               the place it is     verses
        Egypt's      egypts_363      egypt_362           Ezek 30:9, Isa 19:6, Isa 30:7
        Jerusalem's  jerusalems_637  jerusalem_636       Isa 62:1
        Zion's       zions_1264      zion_1263           Isa 62:1
        Samaria's    samarias_1023   samaria_1022        Hos 10:7
        Ashdod's     ashdods_102     ashdod_101          Zeph 2:4

    So selecting "Jerusalem's" in Isaiah 62:1 opens a place called "Jerusalem's",
    named in one verse, and not Jerusalem. Each pair was checked by hand: the
    extra node has no relationship except to those verses.

What this does, for each pair:
    1. points the link in the verse text at the real place (the words in the
       text stay "Jerusalem's");
    2. makes sure each of those verses has its MENTIONS relationship to the real place;
    3. deletes the extra node, but only if nothing except those verses is linked to it.

By default nothing is changed: the script only prints what it would do.
Before applying, it saves the verse texts and the nodes it deletes to
tools/fix_possessive_places_backup_<db>.json.
Safe to run again: once done it reports "nothing to fix".

Usage, from the project root with .venv active:
    python tools/fix_possessive_places.py                  # preview, local database (.env)
    python tools/fix_possessive_places.py --apply          # fix the local database
    python tools/fix_possessive_places.py --aura           # preview, AuraDB (.env.aura)
    python tools/fix_possessive_places.py --aura --apply   # fix AuraDB
"""
import argparse
import json
import sys
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's certificate on Windows)

ROOT = Path(__file__).resolve().parents[1]

# (slug of the extra node, slug of the place it is)
FIXES = [
    ("egypts_363", "egypt_362"),
    ("jerusalems_637", "jerusalem_636"),
    ("zions_1264", "zion_1263"),
    ("samarias_1023", "samaria_1022"),
    ("ashdods_102", "ashdod_101"),
]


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


def needle(slug: str) -> str:
    """The link target exactly as it appears in the text, closing bracket included."""
    return f"/place/{slug})"


def find(driver, db):
    """(verse texts to correct, relationships to add, nodes to delete, problems)."""
    verses, missing, nodes, problems = [], [], [], []
    for extra, real in FIXES:
        there = driver.execute_query(
            "MATCH (n:Place {slug: $slug}) RETURN n.name AS name", {'slug': real}, database_=db).records
        if not there:
            problems.append(f'Place {real} does not exist in this database')
            continue
        rows = driver.execute_query(
            "MATCH (v:Verse) WHERE v.mdText CONTAINS $needle RETURN v.osisRef AS ref, v.mdText AS text ORDER BY ref",
            {'needle': needle(extra)}, database_=db).records
        verses += [{'ref': r['ref'], 'extra': extra, 'real': real, 'name': there[0]['name'], 'text': r['text']}
                   for r in rows]
        # verses that point at the extra node (in the text or by relationship) and not yet at the real place
        rows = driver.execute_query(
            "MATCH (n:Place {slug: $real}) MATCH (v:Verse) "
            "WHERE (v.mdText CONTAINS $old OR EXISTS { (v)-[:MENTIONS]->(:Place {slug: $extra}) }) "
            "AND NOT (v)-[:MENTIONS]->(n) RETURN v.osisRef AS ref ORDER BY ref",
            {'real': real, 'extra': extra, 'old': needle(extra)}, database_=db).records
        missing += [{'ref': r['ref'], 'slug': real} for r in rows]
        node = driver.execute_query(
            "MATCH (x:Place {slug: $extra}) "
            "RETURN properties(x) AS props, [(x)<-[:MENTIONS]-(v:Verse) | v.osisRef] AS mentionedIn, "
            "COUNT { (x)--(o) WHERE NOT o:Verse } AS others",
            {'extra': extra}, database_=db).records
        if node:
            if node[0]['others']:
                problems.append(f'Place {extra} is linked to something besides verses: it is not deleted by this script')
                continue
            nodes.append({'slug': extra, 'real': real, 'properties': dict(node[0]['props']),
                          'mentionedIn': sorted(node[0]['mentionedIn'])})
    return verses, missing, nodes, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--aura', action='store_true', help='AuraDB (.env.aura) instead of the local database')
    ap.add_argument('--apply', action='store_true', help='make the changes (default: preview only)')
    args = ap.parse_args()

    name, env_file = ('AuraDB', '.env.aura') if args.aura else ('local', '.env')
    print(f'{name}:')
    driver, db = connect(env_file)
    with driver:
        verses, missing, nodes, problems = find(driver, db)
        for problem in problems:
            print(f'  STOP: {problem}')
        if problems:
            sys.exit(1)
        if not verses and not missing and not nodes:
            print("  nothing to fix: no place written with 's is left.")
            return

        print(f'  {len(verses)} links to correct in the verse text, {len(missing)} relationships to add, '
              f'{len(nodes)} extra nodes to delete')
        for v in verses:
            print(f'    {v["ref"]}: {v["extra"]} -> {v["real"]} ({v["name"]})')
        for m in missing:
            print(f'    add ({m["ref"]})-[:MENTIONS]->({m["slug"]})')
        for n in nodes:
            print(f'    delete {n["slug"]} "{n["properties"].get("name")}" (was linked from {", ".join(n["mentionedIn"]) or "no verse"})')

        if not args.apply:
            print('  preview only. Run again with --apply to make the changes.')
            return

        backup = Path(__file__).with_name(f'fix_possessive_places_backup_{name.lower()}.json')
        backup.write_text(json.dumps({'verses': verses, 'relationshipsAdded': missing, 'nodesDeleted': nodes},
                                     indent=1, ensure_ascii=True, default=str), encoding='utf-8')
        print(f'  backup written: {backup.name}')

        with driver.session(database=db) as session:
            def work(tx):
                changed = added = deleted = 0
                for extra, real in FIXES:
                    # relationships first, while the extra node still says which verses it was in
                    added += tx.run(
                        "MATCH (n:Place {slug: $real}) MATCH (v:Verse) "
                        "WHERE (v.mdText CONTAINS $old OR EXISTS { (v)-[:MENTIONS]->(:Place {slug: $extra}) }) "
                        "AND NOT (v)-[:MENTIONS]->(n) CREATE (v)-[:MENTIONS]->(n) RETURN count(*) AS n",
                        {'real': real, 'extra': extra, 'old': needle(extra)}).single()['n']
                    changed += tx.run(
                        "MATCH (v:Verse) WHERE v.mdText CONTAINS $old "
                        "SET v.mdText = replace(v.mdText, $old, $new) RETURN count(v) AS n",
                        {'old': needle(extra), 'new': needle(real)}).single()['n']
                    deleted += tx.run(
                        "MATCH (x:Place {slug: $extra}) WHERE NOT EXISTS { (x)--(o) WHERE NOT o:Verse } "
                        "WITH x, count(x) AS n DETACH DELETE x RETURN sum(n) AS n",
                        {'extra': extra}).single()['n'] or 0
                return changed, added, deleted
            changed, added, deleted = session.execute_write(work)
        print(f'  corrected {changed} verse texts, added {added} relationships, deleted {deleted} nodes')

        left_verses, left_missing, left_nodes, _ = find(driver, db)
        ok = (not left_verses and not left_missing and not left_nodes
              and changed == len(verses) and added == len(missing) and deleted == len(nodes))
        print('  RESULT: ' + ("all checks passed, every place written with 's now opens the place itself" if ok
                              else f'CHECKS FAILED - {len(left_verses)} links, {len(left_missing)} relationships '
                                   f'and {len(left_nodes)} nodes still wrong'))
        if not ok:
            sys.exit(1)


if __name__ == '__main__':
    main()
