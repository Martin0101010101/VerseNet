"""
Create the full-text search indexes that /api/search uses.

    entity_name_ft  names of Person, Place, Event, Book and Dictionary nodes
    verse_text_ft   verse text, with English stemming (love / loved / loving)

Indexes only: no data is changed. Safe to run any number of times.

Usage, from the project root with .venv active:
    python tools/search_indexes.py            # local database (.env)
    python tools/search_indexes.py --aura     # AuraDB (.env.aura)
    python tools/search_indexes.py --both     # both
    python tools/search_indexes.py --drop     # remove them again (local)
"""
import argparse
import sys
import time
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's certificate on Windows)

ROOT = Path(__file__).resolve().parents[1]

FULLTEXT_INDEXES = [
    ("entity_name_ft",
     "CREATE FULLTEXT INDEX entity_name_ft IF NOT EXISTS "
     "FOR (n:Person|Place|Event|Book|Dictionary) ON EACH [n.name, n.title, n.term, n.alsoCalled] "
     "OPTIONS { indexConfig: { `fulltext.analyzer`: 'standard-no-stop-words' } }"),
    ("verse_text_ft",
     "CREATE FULLTEXT INDEX verse_text_ft IF NOT EXISTS "
     "FOR (v:Verse) ON EACH [v.verseText] "
     "OPTIONS { indexConfig: { `fulltext.analyzer`: 'english' } }"),
]

CHECKS = [
    ("Search 'Jesus' (names)", 'entity_name_ft', 'jesus^4 OR jesus*^2'),
    ("Search 'love' (verses)", 'verse_text_ft', 'love'),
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


def create(driver, db, name):
    t0 = time.time()
    for index_name, cypher in FULLTEXT_INDEXES:
        driver.execute_query(cypher, database_=db)
        print(f'  {index_name}: created (or already there)')
    print('  waiting for indexes to finish building...')
    driver.execute_query('CALL db.awaitIndexes(600)', database_=db)
    for label, index, lucene in CHECKS:
        rows = driver.execute_query(
            "CALL db.index.fulltext.queryNodes($i, $q, {limit: 3}) YIELD node "
            "RETURN coalesce(node.title, node.name, node.term, node.osisRef, '?') AS hit",
            {'i': index, 'q': lucene}, database_=db).records
        print(f'  {label}: ' + (', '.join(str(r['hit']) for r in rows) or 'NO RESULTS'))
    print(f'  {name}: done in {time.time() - t0:.0f}s')


def drop(driver, db):
    for index_name, _ in FULLTEXT_INDEXES:
        driver.execute_query(f'DROP INDEX {index_name} IF EXISTS', database_=db)
        print(f'  {index_name}: dropped')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = ap.add_mutually_exclusive_group()
    group.add_argument('--aura', action='store_true', help='AuraDB only (.env.aura)')
    group.add_argument('--both', action='store_true', help='local and AuraDB')
    ap.add_argument('--drop', action='store_true', help='remove the indexes instead')
    args = ap.parse_args()

    targets = [('AuraDB', '.env.aura')] if args.aura else [('local', '.env')]
    if args.both:
        targets = [('local', '.env'), ('AuraDB', '.env.aura')]
    for name, env_file in targets:
        print(f'{name}:')
        driver, db = connect(env_file)
        with driver:
            drop(driver, db) if args.drop else create(driver, db, name)


if __name__ == '__main__':
    main()
