"""
Step 3 of the cross-reference pipeline.

Replaces ALL existing :CROSS_REF relationships with the cleaned v2 edges
from data/cross_refs_v2.csv (produced by clean_cross_refs_v2.py).

Usage (from the project root, with .venv active):
    python src/cross_reference/scripts/import_cross_refs_v2.py --dry-run   # checks only, changes nothing
    python src/cross_reference/scripts/import_cross_refs_v2.py             # asks before deleting

Each edge gets:
    votes, confidence ('low'|'medium'|'high'),
    isRange, rangeEnd, rangeSize, sameBook, crossTestament, reciprocal,
    remapped, source='openbible', pipelineVersion='v2'
"""
import argparse
import csv
import sys
import time
from pathlib import Path

from export_verse_index import get_driver

DATA = Path(__file__).resolve().parent.parent / 'data'
IN_FILE = DATA / 'cross_refs_v2.csv'
BATCH = 5000

DELETE_OLD = """
MATCH ()-[r:CROSS_REF]->()
CALL (r) { DELETE r } IN TRANSACTIONS OF 10000 ROWS
"""

CREATE_INDEX = 'CREATE INDEX verse_osis IF NOT EXISTS FOR (v:Verse) ON (v.osisRef)'

INSERT = """
UNWIND $rows AS row
MATCH (a:Verse {osisRef: row.from_verse})
MATCH (b:Verse {osisRef: row.to_verse})
CREATE (a)-[:CROSS_REF {
    votes: row.votes,
    confidence: row.confidence,
    isRange: row.range_end IS NOT NULL,
    rangeEnd: row.range_end,
    rangeSize: row.range_size,
    sameBook: row.same_book,
    crossTestament: row.cross_testament,
    reciprocal: row.reciprocal,
    remapped: row.remapped,
    source: 'openbible',
    pipelineVersion: 'v2'
}]->(b)
RETURN count(*) AS created
"""


def read_rows():
    def b(s):
        return s == 'true'
    with open(IN_FILE, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            yield {
                'from_verse': r['from_verse'],
                'to_verse': r['to_verse'],
                'range_end': r['range_end'] or None,
                'range_size': int(r['range_size']),
                'votes': int(r['votes']),
                'confidence': r['confidence'],
                'same_book': b(r['same_book']),
                'cross_testament': b(r['cross_testament']),
                'reciprocal': b(r['reciprocal']),
                'remapped': b(r['remapped']),
            }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true', help='run checks only, change nothing')
    ap.add_argument('--yes', action='store_true', help='skip the confirmation prompt')
    args = ap.parse_args()

    if not IN_FILE.exists():
        sys.exit(f'Missing {IN_FILE}. Run clean_cross_refs_v2.py first.')
    rows = list(read_rows())

    driver, db = get_driver()
    with driver:
        q = lambda cypher, **p: driver.execute_query(cypher, p, database_=db).records
        verses = q('MATCH (v:Verse) RETURN count(v) AS c')[0]['c']
        existing = q('MATCH ()-[r:CROSS_REF]->() RETURN count(r) AS c')[0]['c']
        print(f'Verse nodes in DB:        {verses:,}')
        print(f'Existing CROSS_REF edges: {existing:,}  (will be deleted)')
        print(f'New edges to import:      {len(rows):,}')

        if args.dry_run:
            print('Dry run: nothing changed.')
            return
        if not args.yes and input('Type YES to replace all CROSS_REF edges: ').strip() != 'YES':
            print('Cancelled.')
            return

        t0 = time.time()
        q(CREATE_INDEX)
        with driver.session(database=db) as s:  # IN TRANSACTIONS needs an auto-commit session
            s.run(DELETE_OLD).consume()
        print(f'Deleted old edges ({time.time() - t0:.0f}s)')

        created = 0
        for i in range(0, len(rows), BATCH):
            res = q(INSERT, rows=rows[i:i + BATCH])
            created += res[0]['created'] if res else 0
            print(f'  {min(i + BATCH, len(rows)):,} / {len(rows):,}', end='\r')
        print()

        final = q('MATCH ()-[r:CROSS_REF]->() RETURN count(r) AS c')[0]['c']
        print(f'Created {created:,} edges; CROSS_REF now = {final:,} ({time.time() - t0:.0f}s)')
        if final != len(rows):
            print(f'WARNING: expected {len(rows):,}. Some verses in the CSV were not found in the DB.')


if __name__ == '__main__':
    main()
