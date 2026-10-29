# Cross-references

A cross-reference links two verses that share a meaningful connection. VerseNet stores **343,555** of them as `CROSS_REF` relationships between `Verse` nodes, from the [OpenBible.info dataset](https://www.openbible.info/labs/cross-references/) (CC-BY).

## Examples

| Kind | Reference | Votes |
|---|---|---|
| Quotation | Isaiah 44:3 → Acts 2:17 ("I will pour my spirit…") | 881 |
| Prophecy and fulfillment | Isaiah 7:14 → Matthew 1:23 ("a virgin shall conceive") | 139 (and 180 in the other direction) |
| Thematic echo | Isaiah 41:10 → Philippians 4:13 ("I will strengthen thee") | 434 |
| Passage reference | Genesis 1:1 → John 1:1–3 | 361 |

The dataset records the two directions as separate edges with separate votes: Matthew 1:23 → Isaiah 7:14 has 180 votes, the reverse has 139.

## What votes mean

Each reference has a `votes` score from OpenBible's community voting. **Voters are site users, not a scholarly panel**, so votes measure how widely a connection is recognized, which is close to popularity. Famous devotional pairs (Philippians 4:13 → Isaiah 41:10 has 1,003 votes) score high, while connections that matter to scholars but are less familiar can score low.

VerseNet groups votes into three `confidence` levels, set from the vote distribution:

| Level | Votes | Edges | Share |
|---|---|---|---|
| `high` | 20+ | 16,427 | top ~5% |
| `medium` | 5–19 | 96,466 | ~28% |
| `low` | 0–4 | 230,662 | ~67% |

"Community agreement" describes this more accurately than "confidence".

## Edge properties

```cypher
(:Verse {osisRef: 'Gen.1.1'})-[:CROSS_REF {votes: 361, confidence: 'high', rangeEnd: 'John.1.3', rangeSize: 3}]->(:Verse {osisRef: 'John.1.1'})
```

| Property | Type | Meaning |
|---|---|---|
| `votes` | Integer | OpenBible community votes, always ≥ 0 |
| `confidence` | String | `low`, `medium` or `high` (see above) |
| `isRange` | Boolean | The target is a passage, not a single verse |
| `rangeEnd` | String | Last verse of the passage, e.g. `John.1.3`; null for single verses |
| `rangeSize` | Integer | Verses in the target passage; 1 for single verses |
| `sameBook` | Boolean | Both verses are in the same book |
| `crossTestament` | Boolean | One verse is in the OT, the other in the NT |
| `reciprocal` | Boolean | The reverse edge (B → A) also exists |
| `remapped` | Boolean | A verse was remapped to KJV numbering (3 John 1:15 → 1:14) |
| `source` / `pipelineVersion` | String | `openbible` / `v2` |

A passage reference points to the **first** verse of the passage. Most passages are about 3 verses; the longest is 182.

## The pipeline

Three scripts in `src/cross_reference/scripts/`. Only the last one writes to the database, so the cleaning rules can be changed and rerun safely.

| Step | Script | Output |
|---|---|---|
| 1. Extract | `export_verse_index.py` | `data/verse_index.csv`: all 31,102 verses, used to validate references |
| 2. Transform | `clean_cross_refs_v2.py` | `data/cross_refs_v2.csv`, plus a rejects file and a JSON report |
| 3. Load | `import_cross_refs_v2.py` | Replaces every `CROSS_REF` edge in Neo4j |

Run from the project root with `.venv` active and Neo4j running:

```powershell
python src/cross_reference/scripts/export_verse_index.py
python src/cross_reference/scripts/clean_cross_refs_v2.py
python src/cross_reference/scripts/import_cross_refs_v2.py --dry-run   # checks counts, changes nothing
python src/cross_reference/scripts/import_cross_refs_v2.py             # asks you to type YES
```

The import deletes the old edges and loads the new ones in batches of 5,000, in about 35 seconds.

### Cleaning rules

| Rule | Example | Action | Rows |
|---|---|---|---|
| Comment and header lines | `#www.openbible.info CC-BY` | Skipped | — |
| Verse ranges | `Col.1.16-Col.1.17` | Kept: edge to the first verse, with `rangeEnd` and `rangeSize` | 87,939 |
| Negative votes | `Gen.1.1 → Exod.31.18` (−37) | Excluded and logged to the rejects file | 1,244 |
| KJV numbering | `3John.1.15` (not in KJV) | Remapped to `3John.1.14` | 5 |
| Unknown verse, self-reference, duplicate | — | Rejected or merged | 0 |

Result: 344,799 raw rows → **343,555 edges**, covering 30,295 of 31,102 verses.

### History

The first version (April 2026, `clean_cross_refs.py`) skipped all 88,150 range rows and imported negatively voted pairs without a flag, giving 256,648 edges. It was replaced in October 2026; see the [Dev log](../devlog.md).

## Useful queries

Strongest references for one verse:
```cypher
MATCH (:Verse {osisRef: 'John.3.16'})-[r:CROSS_REF]-(other:Verse)
RETURN other.osisRef, r.rangeEnd, r.votes, r.confidence
ORDER BY r.votes DESC LIMIT 10
```

Old Testament → New Testament links with high agreement:
```cypher
MATCH (a:Verse)-[r:CROSS_REF {crossTestament: true, confidence: 'high'}]->(b:Verse)
RETURN a.osisRef, b.osisRef, r.votes
ORDER BY r.votes DESC LIMIT 20
```
