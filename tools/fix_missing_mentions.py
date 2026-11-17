"""
Add the MENTIONS relationships that the verse text has but the graph lacks.

What is wrong (found 2026-11-17):
    Every verse carries its text twice: verseText, and mdText in which each
    name is a link, e.g. "[Sodom](/place/sodom_1107)". The graph should have
    one (Verse)-[:MENTIONS]->(Place) for each such link. For places it does
    not: the places whose names run from "Ri..." to "Z" (Rome, Samaria, Sidon,
    Sinai, Sodom, Syria, Tyre, Zion...) have no MENTIONS relationship at all.
    The cut is exact: places are numbered in alphabetical order (the number
    at the end of the slug), and of those numbered 1000 and above 268 have no
    relationship and only 8 have one. The base import linked the first 1,000
    places and then stopped. 1,237 of the 6,824 place links in the text have no relationship,
    and 273 places are affected. In the reader those places open with
    "named in 0 verses" and an empty graph.

What this does:
    reads every link in Verse.mdText, compares it with the MENTIONS
    relationships that exist, and creates the missing ones, for people and
    for places. It never deletes or changes anything. Links to a slug that
    has no node are listed and skipped.

By default nothing is changed: the script only prints what it would do.
Before applying, it saves the list of relationships it is about to add to
tools/fix_missing_mentions_added_<db>.json, so they can be removed again.
Safe to run again: once complete it reports "nothing missing".

Usage, from the project root with .venv active:
    python tools/fix_missing_mentions.py                  # preview, local database (.env)
    python tools/fix_missing_mentions.py --apply          # fix the local database
    python tools/fix_missing_mentions.py --aura           # preview, AuraDB (.env.aura)
    python tools/fix_missing_mentions.py --aura --apply   # fix AuraDB
"""
import argparse
import json
import re
import sys
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's certificate on Windows)

ROOT = Path(__file__).resolve().parents[1]
# [Lot]([/person/lot_1830)  and  [Sodom](/place/sodom_1107)
LINK = re.compile(r"\]\(\[?/(person|place)/([^)\s]+)\)")
LABEL = {"person": "Person", "place": "Place"}
BATCH = 500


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


def links_in_text(md: str) -> set:
    """{('place', 'sodom_1107'), ...} for one verse."""
    return {(kind, slug) for kind, slug in LINK.findall(md or '')}


def find(driver, db):
    """(missing, unknown, totals).

    missing: [{ref, kind, slug, name}] links in the text with no relationship.
    unknown: [{ref, kind, slug}] links to a slug that has no node.
    totals:  {kind: number of links in the text}.
    """
    names = {}
    for kind, label in LABEL.items():
        rows = driver.execute_query(f"MATCH (n:{label}) RETURN n.slug AS slug, n.name AS name", database_=db).records
        names[kind] = {r['slug']: r['name'] for r in rows}

    existing = set()
    rows = driver.execute_query(
        "MATCH (v:Verse)-[:MENTIONS]->(n) WHERE n:Person OR n:Place "
        "RETURN v.osisRef AS ref, CASE WHEN n:Person THEN 'person' ELSE 'place' END AS kind, n.slug AS slug",
        database_=db).records
    for r in rows:
        existing.add((r['ref'], r['kind'], r['slug']))

    missing, unknown, totals = [], [], {'person': 0, 'place': 0}
    rows = driver.execute_query(
        "MATCH (v:Verse) WHERE v.mdText CONTAINS '/person/' OR v.mdText CONTAINS '/place/' "
        "RETURN v.osisRef AS ref, v.mdText AS md", database_=db).records
    for r in rows:
        for kind, slug in sorted(links_in_text(r['md'])):
            totals[kind] += 1
            if slug not in names[kind]:
                unknown.append({'ref': r['ref'], 'kind': kind, 'slug': slug})
            elif (r['ref'], kind, slug) not in existing:
                missing.append({'ref': r['ref'], 'kind': kind, 'slug': slug, 'name': names[kind][slug]})
    missing.sort(key=lambda m: (m['kind'], m['slug'], m['ref']))
    return missing, unknown, totals


def report(missing, unknown, totals):
    for kind in ('person', 'place'):
        mine = [m for m in missing if m['kind'] == kind]
        nodes = {}
        for m in mine:
            nodes[m['slug']] = (m['name'], nodes.get(m['slug'], ('', 0))[1] + 1)
        print(f'  {kind}: {totals[kind]:,} links in the text, {len(mine):,} without a relationship, '
              f'{len(nodes):,} {kind}s affected')
        worst = sorted(nodes.values(), key=lambda x: -x[1])[:8]
        if worst:
            print('    most affected: ' + ', '.join(f'{name} ({n})' for name, n in worst))
    if unknown:
        slugs = sorted({(u['kind'], u['slug']) for u in unknown})
        print(f'  {len(unknown)} links point to a slug that has no node (skipped): '
              + ', '.join(f'{kind}/{slug}' for kind, slug in slugs[:8]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--aura', action='store_true', help='AuraDB (.env.aura) instead of the local database')
    ap.add_argument('--apply', action='store_true', help='make the changes (default: preview only)')
    args = ap.parse_args()

    name, env_file = ('AuraDB', '.env.aura') if args.aura else ('local', '.env')
    print(f'{name}:')
    driver, db = connect(env_file)
    with driver:
        missing, unknown, totals = find(driver, db)
        report(missing, unknown, totals)
        if not missing:
            print('  nothing missing: every link in the text has its relationship. Nothing to do.')
            return
        if not args.apply:
            print(f'  preview only. Run again with --apply to add {len(missing):,} relationships.')
            return

        before = driver.execute_query("MATCH ()-[r]->() RETURN count(r) AS n", database_=db).records[0]['n']
        backup = Path(__file__).with_name(f'fix_missing_mentions_added_{name.lower()}.json')
        backup.write_text(json.dumps(missing, indent=1, ensure_ascii=True), encoding='utf-8')
        print(f'  list of relationships to add written: {backup.name}')

        added = 0
        with driver.session(database=db) as session:
            for kind, label in LABEL.items():
                pairs = [{'ref': m['ref'], 'slug': m['slug']} for m in missing if m['kind'] == kind]
                for i in range(0, len(pairs), BATCH):
                    chunk = pairs[i:i + BATCH]
                    added += session.execute_write(lambda tx, chunk=chunk, label=label: tx.run(
                        f"UNWIND $pairs AS p MATCH (v:Verse {{osisRef: p.ref}}) MATCH (n:{label} {{slug: p.slug}}) "
                        "MERGE (v)-[:MENTIONS]->(n) RETURN count(*) AS n", {'pairs': chunk}).single()['n'])
        after = driver.execute_query("MATCH ()-[r]->() RETURN count(r) AS n", database_=db).records[0]['n']
        print(f'  added {after - before:,} relationships (total {before:,} -> {after:,})')

        left, _, _ = find(driver, db)
        ok = not left and after - before == len(missing) and added == len(missing)
        print('  RESULT: ' + ('all checks passed, every link in the text now has its relationship' if ok
                              else f'CHECKS FAILED - {len(left)} still missing, {after - before} added of {len(missing)}'))
        if not ok:
            sys.exit(1)


if __name__ == '__main__':
    main()
