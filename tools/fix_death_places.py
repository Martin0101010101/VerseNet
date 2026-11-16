"""
Repair the death places in the graph.

What is wrong (found 2026-11-16):
    The base import put each person's real death place into an empty Year
    node (no year, only an `id` that is really a Place id), and filled
    DIED_IN -> Place with a copy of the birth place instead. So Moses "died
    in Egypt" and Jesus "died in Bethlehem".

What this does, in one transaction:
    1. deletes every DIED_IN -> Place edge (all are copies of BORN_IN -> Place)
    2. re-points each DIED_IN -> (empty Year) edge to the Place with the same id
    3. deletes the empty Year nodes

Birth places, birth years and death years are not touched.

By default nothing is changed: the script only prints what it would do.
Before applying, it saves the affected edges to tools/fix_death_places_backup.json.
Safe to run again: once the empty Year nodes are gone it reports "already fixed".

Usage, from the project root with .venv active:
    python tools/fix_death_places.py                  # preview, local database (.env)
    python tools/fix_death_places.py --apply          # fix the local database
    python tools/fix_death_places.py --aura           # preview, AuraDB (.env.aura)
    python tools/fix_death_places.py --aura --apply   # fix AuraDB
"""
import argparse
import json
import sys
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's certificate on Windows)

ROOT = Path(__file__).resolve().parents[1]
BACKUP = Path(__file__).with_name('fix_death_places_backup.json')

COUNTS = """
RETURN
  COUNT { (:Person)-[:BORN_IN]->(:Place) }                     AS bornPlace,
  COUNT { (:Person)-[:DIED_IN]->(:Place) }                     AS diedPlace,
  COUNT { (:Person)-[:DIED_IN]->(y:Year) WHERE y.year IS NULL } AS diedStub,
  COUNT { (y:Year) WHERE y.year IS NULL }                      AS emptyYears,
  COUNT { (:Year) }                                            AS years
"""

# Every DIED_IN -> Place edge, with whether it equals the birth place.
OLD_EDGES = """
MATCH (p:Person)-[:DIED_IN]->(pl:Place)
RETURN p.slug AS person, pl.slug AS place,
       EXISTS { (p)-[:BORN_IN]->(pl) } AS sameAsBirth
ORDER BY person
"""

# Every DIED_IN -> empty Year edge, with the Place its id points to.
STUB_EDGES = """
MATCH (p:Person)-[:DIED_IN]->(y:Year) WHERE y.year IS NULL
OPTIONAL MATCH (pl:Place {id: y.id})
RETURN p.slug AS person, p.name AS name, y.id AS stubId, pl.slug AS place, pl.name AS placeName
ORDER BY person
"""

STEP_1 = "MATCH (:Person)-[d:DIED_IN]->(:Place) DELETE d RETURN count(d) AS n"
STEP_2 = """
MATCH (p:Person)-[d:DIED_IN]->(y:Year) WHERE y.year IS NULL
MATCH (pl:Place {id: y.id})
MERGE (p)-[:DIED_IN]->(pl)
DELETE d
RETURN count(d) AS n
"""
STEP_3 = "MATCH (y:Year) WHERE y.year IS NULL AND NOT (y)--() DELETE y RETURN count(y) AS n"

SPOT_CHECKS = {'moses_2108': 'Mount Nebo', 'jesus_905': 'Jerusalem', 'aaron_1': 'Mount Hor'}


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


def rows(driver, db, cypher):
    return [r.data() for r in driver.execute_query(cypher, database_=db).records]


def show(label, c):
    print(f'  {label}: born-in-place {c["bornPlace"]}, died-in-place {c["diedPlace"]}, '
          f'died-in-empty-year {c["diedStub"]}, empty Year nodes {c["emptyYears"]}, Year nodes {c["years"]}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--aura', action='store_true', help='AuraDB (.env.aura) instead of the local database')
    ap.add_argument('--apply', action='store_true', help='make the changes (default: preview only)')
    args = ap.parse_args()

    name, env_file = ('AuraDB', '.env.aura') if args.aura else ('local', '.env')
    print(f'{name}:')
    driver, db = connect(env_file)
    with driver:
        before = rows(driver, db, COUNTS)[0]
        show('before', before)
        if before['emptyYears'] == 0:
            print('  already fixed: no empty Year nodes. Nothing to do.')
            return

        old = rows(driver, db, OLD_EDGES)
        stubs = rows(driver, db, STUB_EDGES)

        # Safety checks: stop rather than guess if the data is not what we expect.
        not_copies = [e for e in old if not e['sameAsBirth']]
        if not_copies:
            sys.exit(f'  STOP: {len(not_copies)} DIED_IN -> Place edges differ from the birth place '
                     f'(e.g. {not_copies[0]}). They may be real data; not deleting anything.')
        unmatched = [s for s in stubs if s['place'] is None]
        if unmatched:
            sys.exit(f'  STOP: {len(unmatched)} empty Year nodes have no matching Place '
                     f'(e.g. {unmatched[0]}). Not changing anything.')

        print(f'  plan: delete {len(old)} wrong death-place edges, '
              f'restore {len(stubs)} real ones, delete {before["emptyYears"]} empty Year nodes')
        for s in stubs:
            if s['person'] in SPOT_CHECKS:
                print(f'    {s["name"]} -> {s["placeName"]}')

        if not args.apply:
            print('  preview only. Run again with --apply to make the changes.')
            return

        backup = BACKUP.with_name(f'fix_death_places_backup_{name.lower()}.json')
        backup.write_text(json.dumps({'deleted_died_in_place': old, 'restored_from_stub': stubs}, indent=1),
                          encoding='utf-8')
        print(f'  backup written: {backup.name}')

        with driver.session(database=db) as session:
            def work(tx):
                return [tx.run(q).single()['n'] for q in (STEP_1, STEP_2, STEP_3)]
            n1, n2, n3 = session.execute_write(work)
        print(f'  deleted {n1} wrong edges, restored {n2} death places, deleted {n3} empty Year nodes')

        after = rows(driver, db, COUNTS)[0]
        show('after ', after)
        ok = (after['diedStub'] == 0 and after['emptyYears'] == 0
              and after['bornPlace'] == before['bornPlace']
              and after['years'] == before['years'] - before['emptyYears'])
        for slug, expected in SPOT_CHECKS.items():
            got = driver.execute_query(
                'MATCH (:Person {slug: $s})-[:DIED_IN]->(pl:Place) RETURN collect(pl.name) AS names',
                {'s': slug}, database_=db).records[0]['names']
            good = got == [expected]
            ok = ok and good
            print(f'  check {slug}: died in {got} ' + ('OK' if good else f'EXPECTED [{expected}]'))
        print('  RESULT: ' + ('all checks passed' if ok else 'CHECKS FAILED - see above'))
        if not ok:
            sys.exit(1)


if __name__ == '__main__':
    main()
