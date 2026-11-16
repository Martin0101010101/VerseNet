"""
Copy the local VerseNet graph to a Neo4j AuraDB Free instance.

AuraDB Free allows 200,000 nodes and 400,000 relationships. The full local
graph has about 431,500 relationships, so this script skips CROSS_REF edges
with fewer than --min-votes votes (default 3, which leaves about 298,000).
Everything else (every node, every other relationship type) is copied as is.

Credentials:
    .env       local database  (NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD)
    .env.aura  AuraDB instance (the credentials file Aura lets you download)

Usage, from the project root with .venv active and local Neo4j running:
    python tools/migrate_to_aura.py --dry-run      # counts only, writes nothing
    python tools/migrate_to_aura.py                # copy into an EMPTY Aura database
    python tools/migrate_to_aura.py --reset        # wipe Aura first, then copy
    python tools/migrate_to_aura.py --verify       # compare counts, writes nothing
"""
import argparse
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's certificate on Windows)
from search_indexes import FULLTEXT_INDEXES

ROOT = Path(__file__).resolve().parents[1]
AURA_NODE_LIMIT = 200_000
AURA_REL_LIMIT = 400_000
BATCH = 5_000
TEMP_LABEL = '_Migrating'
TEMP_KEY = '_mid'

# Indexes the API relies on (created on Aura after the copy).
INDEXES = [
    ('verse_osis', 'Verse', 'osisRef'),
    ('verse_id', 'Verse', 'verseId'),
    ('person_name', 'Person', 'name'),
    ('person_slug', 'Person', 'slug'),
    ('place_name', 'Place', 'name'),
    ('place_slug', 'Place', 'slug'),
    ('event_title', 'Event', 'title'),
    ('book_osis', 'Book', 'osisRef'),
    ('dictionary_term', 'Dictionary', 'term'),
]


def read_env(path: Path) -> dict:
    if not path.exists():
        sys.exit(f'Missing {path.name}. See the instructions at the top of this script.')
    env = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    for key in ('NEO4J_URI', 'NEO4J_USERNAME', 'NEO4J_PASSWORD'):
        if not env.get(key):
            sys.exit(f'{path.name} has no {key}.')
    return env


def connect(env: dict, name: str):
    driver = GraphDatabase.driver(env['NEO4J_URI'], auth=(env['NEO4J_USERNAME'], env['NEO4J_PASSWORD']))
    try:
        driver.verify_connectivity()
    except Exception as exc:  # noqa: BLE001 - show a friendly message for any connection failure
        sys.exit(f'Could not connect to the {name} database ({env["NEO4J_URI"]}): {exc}\n'
                 + ('Is Neo4j Desktop running the VerseNet database?' if name == 'local'
                    else 'Is the Aura instance RUNNING in console.neo4j.io? A new instance can take several '
                         'minutes before its address works. Unused Free instances are paused, and deleted after 30 days.'))
    return driver, env.get('NEO4J_DATABASE') or None


def q(driver, db, cypher, **params):
    return driver.execute_query(cypher, params, database_=db).records


def run_auto(driver, db, cypher, **params):
    """For CALL { } IN TRANSACTIONS, which needs an auto-commit transaction."""
    with driver.session(database=db) as s:
        s.run(cypher, params).consume()


def esc(name: str) -> str:
    return '`' + name.replace('`', '``') + '`'


def plan(src, sdb, min_votes):
    labels = {r['label']: r['n'] for r in q(src, sdb,
        'MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS n ORDER BY n DESC')}
    nodes = q(src, sdb, 'MATCH (n) RETURN count(n) AS n')[0]['n']
    rels = {r['t']: r['n'] for r in q(src, sdb,
        'MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n ORDER BY n DESC')}
    kept_xref = q(src, sdb,
        'MATCH ()-[r:CROSS_REF]->() WHERE coalesce(r.votes, 0) >= $m RETURN count(r) AS n', m=min_votes)[0]['n']
    kept = dict(rels)
    if 'CROSS_REF' in kept:
        kept['CROSS_REF'] = kept_xref
    return nodes, labels, rels, kept


def print_plan(nodes, labels, rels, kept, min_votes):
    total_src, total_kept = sum(rels.values()), sum(kept.values())
    print(f'\nNodes to copy: {nodes:,}  (Aura Free limit {AURA_NODE_LIMIT:,})')
    for label, n in labels.items():
        print(f'  {label:<14} {n:>8,}')
    print(f'\nRelationships: {total_src:,} local -> {total_kept:,} to copy  (limit {AURA_REL_LIMIT:,})')
    for t, n in rels.items():
        note = f'  (only votes >= {min_votes})' if t == 'CROSS_REF' else ''
        print(f'  {t:<16} {n:>8,} -> {kept[t]:>8,}{note}')
    ok = nodes <= AURA_NODE_LIMIT and total_kept <= AURA_REL_LIMIT
    print(f'\n{"Fits" if ok else "DOES NOT FIT"} in AuraDB Free '
          f'(relationship headroom: {AURA_REL_LIMIT - total_kept:,}).')
    return ok


def copy_nodes(src, sdb, dst, ddb):
    print('\nCopying nodes...')
    rows = q(src, sdb, 'MATCH (n) RETURN elementId(n) AS id, labels(n) AS labels, properties(n) AS props')
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(sorted(r['labels']))].append({'id': r['id'], 'props': r['props']})
    done = 0
    for labels, items in groups.items():
        label_str = ''.join(':' + esc(l) for l in labels + (TEMP_LABEL,))
        cypher = f'UNWIND $rows AS row CREATE (n{label_str}) SET n = row.props, n.{TEMP_KEY} = row.id'
        for i in range(0, len(items), BATCH):
            q(dst, ddb, cypher, rows=items[i:i + BATCH])
            done += len(items[i:i + BATCH])
            print(f'  {done:,} / {len(rows):,}', end='\r')
    print(f'  {done:,} / {len(rows):,} nodes')
    return done


def rel_cypher(rel_type):
    return (f'UNWIND $rows AS row '
            f'MATCH (a:{esc(TEMP_LABEL)} {{{TEMP_KEY}: row.s}}) '
            f'MATCH (b:{esc(TEMP_LABEL)} {{{TEMP_KEY}: row.t}}) '
            f'CREATE (a)-[r:{esc(rel_type)}]->(b) SET r = row.props')


def copy_rels(src, sdb, dst, ddb, min_votes, expected):
    """Stream relationships from the local database and write them in batches,
    so the ~300,000 rows never sit in memory all at once."""
    print('Copying relationships...')
    buffers = defaultdict(list)
    done = 0

    def flush(rel_type):
        nonlocal done
        rows = buffers.pop(rel_type, [])
        if rows:
            q(dst, ddb, rel_cypher(rel_type), rows=rows)
            done += len(rows)
            print(f'  {done:,} / {expected:,}', end='\r')

    with src.session(database=sdb) as s:
        result = s.run('''
            MATCH (a)-[r]->(b)
            WHERE NOT (type(r) = 'CROSS_REF' AND coalesce(r.votes, 0) < $m)
            RETURN elementId(a) AS s, elementId(b) AS t, type(r) AS type, properties(r) AS props
        ''', m=min_votes)
        for r in result:
            buffers[r['type']].append({'s': r['s'], 't': r['t'], 'props': r['props']})
            if len(buffers[r['type']]) >= BATCH:
                flush(r['type'])
    for rel_type in list(buffers):
        flush(rel_type)
    print(f'  {done:,} / {expected:,} relationships')
    return done


def counts(driver, db):
    nodes = Counter({r['label']: r['n'] for r in q(driver, db,
        'MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS n')})
    rels = Counter({r['t']: r['n'] for r in q(driver, db,
        'MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n')})
    return nodes, rels


def verify(src, sdb, dst, ddb, min_votes):
    _, labels, _, kept = plan(src, sdb, min_votes)
    a_nodes, a_rels = counts(dst, ddb)
    ok = True
    print(f'\n{"":<16}{"expected":>10}{"on Aura":>10}')
    for label, n in labels.items():
        mark = 'ok' if a_nodes.get(label, 0) == n else 'MISMATCH'
        ok &= mark == 'ok'
        print(f'  {label:<14}{n:>10,}{a_nodes.get(label, 0):>10,}  {mark}')
    for t, n in kept.items():
        mark = 'ok' if a_rels.get(t, 0) == n else 'MISMATCH'
        ok &= mark == 'ok'
        print(f'  {t:<14}{n:>10,}{a_rels.get(t, 0):>10,}  {mark}')
    leftovers = q(dst, ddb, f'MATCH (n) WHERE n.{TEMP_KEY} IS NOT NULL OR n:{esc(TEMP_LABEL)} RETURN count(n) AS n')[0]['n']
    if leftovers:
        ok = False
        print(f'  {leftovers:,} nodes still carry migration markers')
    sample = q(dst, ddb, '''
        MATCH (:Verse {osisRef: 'John.3.16'})-[r:CROSS_REF]->(o:Verse)
        RETURN o.osisRef AS ref, r.votes AS votes ORDER BY votes DESC LIMIT 3''')
    print('\nSample, John 3:16 strongest cross-references on Aura:',
          ', '.join(f'{r["ref"]} ({r["votes"]})' for r in sample) or 'none found')
    print('\nVERIFIED: Aura matches the plan.' if ok else '\nVerification found problems (see above).')
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--min-votes', type=int, default=3, help='keep CROSS_REF edges with at least this many votes (default 3)')
    ap.add_argument('--dry-run', action='store_true', help='show what would be copied, write nothing')
    ap.add_argument('--reset', action='store_true', help='delete everything on Aura before copying')
    ap.add_argument('--verify', action='store_true', help='compare local and Aura counts, write nothing')
    ap.add_argument('--yes', action='store_true', help='skip confirmation prompts')
    args = ap.parse_args()

    src, sdb = connect(read_env(ROOT / '.env'), 'local')
    dst, ddb = connect(read_env(ROOT / '.env.aura'), 'Aura')
    with src, dst:
        if args.verify:
            sys.exit(0 if verify(src, sdb, dst, ddb, args.min_votes) else 1)

        nodes, labels, rels, kept = plan(src, sdb, args.min_votes)
        fits = print_plan(nodes, labels, rels, kept, args.min_votes)
        existing = q(dst, ddb, 'MATCH (n) RETURN count(n) AS n')[0]['n']
        print(f'Aura currently holds {existing:,} nodes.')
        if args.dry_run:
            print('Dry run: nothing written.')
            return
        if not fits:
            sys.exit('Raise --min-votes until it fits.')
        if existing and not args.reset:
            sys.exit('Aura is not empty. Rerun with --reset to wipe it first.')
        if not args.yes and input('Type YES to copy into Aura: ').strip() != 'YES':
            print('Cancelled.')
            return

        t0 = time.time()
        if existing:
            print('Wiping Aura...')
            run_auto(dst, ddb, 'MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 5000 ROWS')
        q(dst, ddb, f'CREATE INDEX migrating_mid IF NOT EXISTS FOR (n:{esc(TEMP_LABEL)}) ON (n.{TEMP_KEY})')
        q(dst, ddb, 'CALL db.awaitIndexes(300)')

        copy_nodes(src, sdb, dst, ddb)
        copy_rels(src, sdb, dst, ddb, args.min_votes, sum(kept.values()))

        print('Removing migration markers...')
        run_auto(dst, ddb, f'MATCH (n:{esc(TEMP_LABEL)}) CALL (n) {{ REMOVE n:{esc(TEMP_LABEL)}, n.{TEMP_KEY} }} IN TRANSACTIONS OF 10000 ROWS')
        q(dst, ddb, 'DROP INDEX migrating_mid IF EXISTS')

        print('Creating indexes...')
        for name, label, prop in INDEXES:
            q(dst, ddb, f'CREATE INDEX {name} IF NOT EXISTS FOR (n:{esc(label)}) ON (n.{esc(prop)})')
        for _, cypher in FULLTEXT_INDEXES:  # full-text search indexes used by /api/search
            q(dst, ddb, cypher)
        q(dst, ddb, 'CALL db.awaitIndexes(300)')
        print(f'Copy finished in {time.time() - t0:.0f}s.')

        verify(src, sdb, dst, ddb, args.min_votes)


if __name__ == '__main__':
    main()
