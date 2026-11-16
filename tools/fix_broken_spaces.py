"""
Replace the broken space character in text fields with a normal space.

What is wrong (found 2026-11-16):
    25 Person descriptions contain the Unicode replacement character (code
    point FFFD) where a space should be, always between a book number and its
    name: "1?Samuel", "2?Chronicles". It came with the base import.

What this does:
    replaces that character with a normal space in Person.description,
    Place.description, Dictionary.dictText, Verse.verseText and Verse.mdText.
    Nothing else in the text is changed.

By default nothing is changed: the script only prints what it would do.
Before applying, it saves the original text to tools/fix_broken_spaces_backup_<db>.json.
Safe to run again: once clean it reports "already clean".

Usage, from the project root with .venv active:
    python tools/fix_broken_spaces.py                  # preview, local database (.env)
    python tools/fix_broken_spaces.py --apply          # fix the local database
    python tools/fix_broken_spaces.py --aura           # preview, AuraDB (.env.aura)
    python tools/fix_broken_spaces.py --aura --apply   # fix AuraDB
"""
import argparse
import json
import sys
from pathlib import Path

from neo4j import GraphDatabase

import _certs  # noqa: F401  (lets Python verify Aura's certificate on Windows)

ROOT = Path(__file__).resolve().parents[1]
BAD = chr(0xFFFD)   # written this way so no editor or tool can mangle it

# (label, property, key property used to name the node in the backup)
FIELDS = [
    ("Person", "description", "slug"),
    ("Place", "description", "slug"),
    ("Dictionary", "dictText", "id"),
    ("Verse", "verseText", "osisRef"),
    ("Verse", "mdText", "osisRef"),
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


def find(driver, db):
    """Every affected value: [{label, prop, key, text}]."""
    found = []
    for label, prop, key in FIELDS:
        records = driver.execute_query(
            f"MATCH (n:{label}) WHERE n.{prop} CONTAINS $bad RETURN n.{key} AS key, n.{prop} AS text ORDER BY key",
            {'bad': BAD}, database_=db).records
        found += [{'label': label, 'prop': prop, 'keyProp': key, 'key': r['key'], 'text': r['text']} for r in records]
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--aura', action='store_true', help='AuraDB (.env.aura) instead of the local database')
    ap.add_argument('--apply', action='store_true', help='make the changes (default: preview only)')
    args = ap.parse_args()

    name, env_file = ('AuraDB', '.env.aura') if args.aura else ('local', '.env')
    print(f'{name}:')
    driver, db = connect(env_file)
    with driver:
        found = find(driver, db)
        if not found:
            print('  already clean: no broken space characters. Nothing to do.')
            return

        by_field = {}
        for item in found:
            field = f'{item["label"]}.{item["prop"]}'
            by_field[field] = by_field.get(field, 0) + 1
        total_chars = sum(item['text'].count(BAD) for item in found)
        print(f'  found {total_chars} broken characters in {len(found)} values: '
              + ', '.join(f'{field} {n}' for field, n in by_field.items()))
        for item in found[:5]:
            i = item['text'].index(BAD)
            before = item['text'][max(0, i - 12):i + 14].replace(BAD, '?')
            after = item['text'][max(0, i - 12):i + 14].replace(BAD, ' ')
            print(f'    {item["key"]}: "{before}" -> "{after}"')

        if not args.apply:
            print('  preview only. Run again with --apply to make the changes.')
            return

        backup = Path(__file__).with_name(f'fix_broken_spaces_backup_{name.lower()}.json')
        backup.write_text(json.dumps(found, indent=1, ensure_ascii=True), encoding='utf-8')
        print(f'  backup written: {backup.name}')

        with driver.session(database=db) as session:
            def work(tx):
                changed = 0
                for label, prop, _ in FIELDS:
                    changed += tx.run(
                        f"MATCH (n:{label}) WHERE n.{prop} CONTAINS $bad "
                        f"SET n.{prop} = replace(n.{prop}, $bad, ' ') RETURN count(n) AS n",
                        {'bad': BAD}).single()['n']
                return changed
            changed = session.execute_write(work)
        print(f'  fixed {changed} values')

        left = find(driver, db)
        ok = not left and changed == len(found)
        print('  RESULT: ' + ('all checks passed, no broken characters left' if ok
                              else f'CHECKS FAILED - {len(left)} values still affected'))
        if not ok:
            sys.exit(1)


if __name__ == '__main__':
    main()
