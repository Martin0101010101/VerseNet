"""
Repair the four names in the verse text that link to a node that does not exist.

What is wrong (found 2026-11-17 by tools/check_all.py):
    In Verse.mdText every name is a link to its node, e.g.
    "[Lot]([/person/lot_1830)". Four link targets are misspelled in the base
    data, in 14 verses, so selecting the name in the reader gives "not found":

        in the text                          the node that exists
        person/daughter_of_lot_-_older_985   daughter_of_lot_older_985
        person/daughter_of_lot_-_younger_984 daughter_of_lot_younger_984
        person/timna_2859                    timna_2860   (Timna, Gen 36:12)
        place/valesuccoth_1194               valley_of_succoth_1221

    Each right-hand node was checked by hand: same name, and for Timna the
    node is already linked to the same two verses.

What this does:
    corrects those link targets in Verse.mdText, and makes sure each corrected
    verse has its MENTIONS relationship to the node. Nothing else is changed.

By default nothing is changed: the script only prints what it would do.
Before applying, it saves the original text of the verses to
tools/fix_dead_links_backup_<db>.json.
Safe to run again: once done it reports "nothing to fix".

Usage, from the project root with .venv active:
    python tools/fix_dead_links.py                  # preview, local database (.env)
    python tools/fix_dead_links.py --apply          # fix the local database
    python tools/fix_dead_links.py --aura           # preview, AuraDB (.env.aura)
    python tools/fix_dead_links.py --aura --apply   # fix AuraDB
"""
import argparse
import json
import sys
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's certificate on Windows)

ROOT = Path(__file__).resolve().parents[1]

# (label, slug written in the text, slug of the node that exists)
FIXES = [
    ("Person", "daughter_of_lot_-_older_985", "daughter_of_lot_older_985"),
    ("Person", "daughter_of_lot_-_younger_984", "daughter_of_lot_younger_984"),
    ("Person", "timna_2859", "timna_2860"),
    ("Place", "valesuccoth_1194", "valley_of_succoth_1221"),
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


def needle(label: str, slug: str) -> str:
    """The link target exactly as it appears in the text, closing bracket included."""
    return f"/{label.lower()}/{slug})"


def find(driver, db):
    """(verses to correct, relationships to add, problems)."""
    verses, missing, problems = [], [], []
    for label, wrong, right in FIXES:
        exists = driver.execute_query(
            f"MATCH (n:{label} {{slug: $slug}}) RETURN n.name AS name", {'slug': right}, database_=db).records
        if not exists:
            problems.append(f'{label} {right} does not exist in this database')
            continue
        if driver.execute_query(
                f"MATCH (n:{label} {{slug: $slug}}) RETURN count(n) AS n", {'slug': wrong}, database_=db).records[0]['n']:
            problems.append(f'{label} {wrong} exists after all: its links are not wrong here')
            continue
        rows = driver.execute_query(
            "MATCH (v:Verse) WHERE v.mdText CONTAINS $needle RETURN v.osisRef AS ref, v.mdText AS text ORDER BY ref",
            {'needle': needle(label, wrong)}, database_=db).records
        verses += [{'ref': r['ref'], 'label': label, 'wrong': wrong, 'right': right,
                    'name': exists[0]['name'], 'text': r['text']} for r in rows]
        # verses that point at the node (now, or once corrected) but have no relationship to it
        rows = driver.execute_query(
            f"MATCH (n:{label} {{slug: $right}}) MATCH (v:Verse) "
            "WHERE (v.mdText CONTAINS $old OR v.mdText CONTAINS $new) AND NOT (v)-[:MENTIONS]->(n) "
            "RETURN v.osisRef AS ref ORDER BY ref",
            {'right': right, 'old': needle(label, wrong), 'new': needle(label, right)}, database_=db).records
        missing += [{'ref': r['ref'], 'label': label, 'slug': right} for r in rows]
    return verses, missing, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--aura', action='store_true', help='AuraDB (.env.aura) instead of the local database')
    ap.add_argument('--apply', action='store_true', help='make the changes (default: preview only)')
    args = ap.parse_args()

    name, env_file = ('AuraDB', '.env.aura') if args.aura else ('local', '.env')
    print(f'{name}:')
    driver, db = connect(env_file)
    with driver:
        verses, missing, problems = find(driver, db)
        for problem in problems:
            print(f'  STOP: {problem}')
        if problems:
            sys.exit(1)
        if not verses and not missing:
            print('  nothing to fix: no misspelled link targets, and every relationship is there.')
            return

        print(f'  {len(verses)} links to correct in the verse text, {len(missing)} relationships to add')
        by_fix = {}
        for v in verses:
            by_fix.setdefault((v['wrong'], v['right'], v['name']), []).append(v['ref'])
        for (wrong, right, node_name), refs in by_fix.items():
            print(f'    {wrong} -> {right} ({node_name}): {", ".join(refs)}')
        for m in missing:
            print(f'    add ({m["ref"]})-[:MENTIONS]->({m["slug"]})')

        if not args.apply:
            print('  preview only. Run again with --apply to make the changes.')
            return

        backup = Path(__file__).with_name(f'fix_dead_links_backup_{name.lower()}.json')
        backup.write_text(json.dumps({'verses': verses, 'relationshipsAdded': missing}, indent=1, ensure_ascii=True),
                          encoding='utf-8')
        print(f'  backup written: {backup.name}')

        with driver.session(database=db) as session:
            def work(tx):
                changed = added = 0
                for label, wrong, right in FIXES:
                    changed += tx.run(
                        "MATCH (v:Verse) WHERE v.mdText CONTAINS $old "
                        "SET v.mdText = replace(v.mdText, $old, $new) RETURN count(v) AS n",
                        {'old': needle(label, wrong), 'new': needle(label, right)}).single()['n']
                    added += tx.run(
                        f"MATCH (n:{label} {{slug: $right}}) MATCH (v:Verse) "
                        "WHERE v.mdText CONTAINS $new AND NOT (v)-[:MENTIONS]->(n) "
                        "CREATE (v)-[:MENTIONS]->(n) RETURN count(*) AS n",
                        {'right': right, 'new': needle(label, right)}).single()['n']
                return changed, added
            changed, added = session.execute_write(work)
        print(f'  corrected {changed} verse texts, added {added} relationships')

        left_verses, left_missing, _ = find(driver, db)
        ok = not left_verses and not left_missing and added == len(missing)
        print('  RESULT: ' + ('all checks passed, every corrected name now opens its node' if ok
                              else f'CHECKS FAILED - {len(left_verses)} links and {len(left_missing)} relationships still wrong'))
        if not ok:
            sys.exit(1)


if __name__ == '__main__':
    main()
