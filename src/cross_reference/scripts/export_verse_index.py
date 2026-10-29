"""
Step 1 of the cross-reference pipeline.

Exports every Verse node (osisRef, verseId, testament) from Neo4j to
data/verse_index.csv, so clean_cross_refs_v2.py can validate references
against exactly what is in the database.

Usage (from the project root, with .venv active):
    python src/cross_reference/scripts/export_verse_index.py
"""
import csv
import os
from pathlib import Path

from neo4j import GraphDatabase

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parents[2]
OUT_FILE = HERE.parent / 'data' / 'verse_index.csv'


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_driver():
    load_env_file(PROJECT_ROOT / '.env')
    uri = os.getenv('NEO4J_URI', 'neo4j://127.0.0.1:7687')
    auth = (os.getenv('NEO4J_USERNAME', 'neo4j'), os.getenv('NEO4J_PASSWORD', ''))
    return GraphDatabase.driver(uri, auth=auth), os.getenv('NEO4J_DATABASE') or None


QUERY = """
MATCH (t:Testament)-[:CONTAINS]->(:Book)-[:CONTAINS]->(:Chapter)-[:CONTAINS]->(v:Verse)
RETURN DISTINCT v.osisRef AS osisRef, v.verseId AS verseId, t.title AS testament
ORDER BY verseId
"""


def main():
    driver, database = get_driver()
    with driver:
        records, _, _ = driver.execute_query(QUERY, database_=database)
    with open(OUT_FILE, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['osisRef', 'verseId', 'testament'])
        for r in records:
            w.writerow([r['osisRef'], r['verseId'], r['testament']])
    print(f'Exported {len(records):,} verses -> {OUT_FILE}')


if __name__ == '__main__':
    main()
