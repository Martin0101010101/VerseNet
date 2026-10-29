"""
VerseNet cross-reference cleaning pipeline (v2).

Input : data/cross_references.txt   (raw OpenBible export, tab-separated)
        data/verse_index.csv        (osisRef, verseId, testament - one row per Verse node)
Output: data/cross_refs_v2.csv      (clean edges, ready for import_cross_refs_v2.py)
        data/cross_refs_v2_rejects.csv
        data/cross_refs_v2_report.json

Rules (in order):
  R1  Parse        - skip header/comment lines; votes must be an integer.
  R2  Versification- KJV has no 3 John 1:15 (its text is inside 1:14), so remap it to 3John.1.14.
  R3  Validate     - every verse must exist in verse_index.csv; otherwise -> rejects.
  R4  Ranges       - "Col.1.16-Col.1.17" is KEPT (v1 dropped 25.6% of rows here).
                     Edge points to the first verse; rangeEnd + rangeSize are stored.
  R5  Self-refs    - an edge from a verse to itself is rejected.
  R6  Duplicates   - same (from, to, rangeEnd) after R2: keep one edge, max votes.
  R7  Disputed     - votes < 0 (users voted the link wrong) -> rejects, not imported.
      Confidence   - by vote percentile of the remaining edges:
                     0-4 'low' (bottom ~67%), 5-19 'medium' (~67th-95th pct), >= 20 'high' (top ~5%).
  R8  Context      - sameBook, crossTestament, reciprocal (B->A also exists).
"""
import csv
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
RAW_FILE = os.path.join(DATA, 'cross_references.txt')
VERSE_INDEX = os.path.join(DATA, 'verse_index.csv')
OUT_FILE = os.path.join(DATA, 'cross_refs_v2.csv')
REJECT_FILE = os.path.join(DATA, 'cross_refs_v2_rejects.csv')
REPORT_FILE = os.path.join(DATA, 'cross_refs_v2_report.json')

VERSIFICATION_MAP = {'3John.1.15': '3John.1.14'}

OUT_FIELDS = ['from_verse', 'to_verse', 'range_end', 'range_size', 'votes',
              'confidence', 'same_book', 'cross_testament', 'reciprocal', 'remapped']


def confidence(votes):
    if votes < 5:
        return 'low'
    if votes < 20:
        return 'medium'
    return 'high'


def load_verse_index():
    """osisRef -> (canonical position, testament)."""
    with open(VERSE_INDEX, encoding='utf-8') as f:
        rows = sorted(csv.DictReader(f), key=lambda r: r['verseId'])
    return {r['osisRef']: (i, r['testament']) for i, r in enumerate(rows)}


def book_of(osis_ref):
    return osis_ref.split('.')[0]


def clean():
    index = load_verse_index()
    stats = Counter()
    rejects = []
    edges = {}  # (from, to, range_end) -> edge dict

    with open(RAW_FILE, encoding='utf-8') as f:
        for line_no, row in enumerate(csv.reader(f, delimiter='\t'), start=1):
            # R1 parse
            if not row or row[0].startswith('#') or row[0] == 'From Verse':
                stats['skipped_header_or_comment'] += 1
                continue
            stats['raw_rows'] += 1
            if len(row) < 3 or not row[2].strip().lstrip('-').isdigit():
                rejects.append([line_no, *row[:3], 'R1_unparseable'])
                continue
            src, dst, votes = row[0].strip(), row[1].strip(), int(row[2])

            # R7 disputed: users voted this link wrong -> do not import
            if votes < 0:
                rejects.append([line_no, row[0], row[1], row[2], 'R7_disputed'])
                continue

            # R4 ranges (split before remapping/validation)
            start, _, end = dst.partition('-')
            end = end or None

            # R2 versification
            remapped = False
            if src in VERSIFICATION_MAP:
                src, remapped = VERSIFICATION_MAP[src], True
            if start in VERSIFICATION_MAP:
                start, remapped = VERSIFICATION_MAP[start], True
            if end in VERSIFICATION_MAP:
                end, remapped = VERSIFICATION_MAP[end], True
            if remapped:
                stats['remapped_versification'] += 1
            if end == start:  # a remap can collapse a range into one verse
                end = None

            # R3 validate
            missing = [v for v in (src, start, end) if v and v not in index]
            if missing:
                rejects.append([line_no, row[0], row[1], row[2], 'R3_unknown_verse:' + '|'.join(missing)])
                continue

            # R5 self-reference
            if src == start and end is None:
                rejects.append([line_no, row[0], row[1], row[2], 'R5_self_reference'])
                continue

            range_size = 1
            if end:
                range_size = index[end][0] - index[start][0] + 1
                if range_size < 1:
                    rejects.append([line_no, row[0], row[1], row[2], 'R4_reversed_range'])
                    continue
                stats['ranges_kept'] += 1

            # R6 duplicates
            key = (src, start, end)
            if key in edges:
                stats['duplicates_merged'] += 1
                edges[key]['votes'] = max(edges[key]['votes'], votes)
                edges[key]['remapped'] = edges[key]['remapped'] or remapped
                continue
            edges[key] = {'from_verse': src, 'to_verse': start, 'range_end': end or '',
                          'range_size': range_size, 'votes': votes, 'remapped': remapped}

    # R7 + R8
    pair_set = {(e['from_verse'], e['to_verse']) for e in edges.values()}
    for e in edges.values():
        e['confidence'] = confidence(e['votes'])
        e['same_book'] = book_of(e['from_verse']) == book_of(e['to_verse'])
        e['cross_testament'] = index[e['from_verse']][1] != index[e['to_verse']][1]
        e['reciprocal'] = (e['to_verse'], e['from_verse']) in pair_set

    ordered = sorted(edges.values(), key=lambda e: (index[e['from_verse']][0], -e['votes']))
    with open(OUT_FILE, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=OUT_FIELDS)
        w.writeheader()
        for e in ordered:
            w.writerow({k: (str(e[k]).lower() if isinstance(e[k], bool) else e[k]) for k in OUT_FIELDS})

    with open(REJECT_FILE, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['line', 'from_verse', 'to_verse', 'votes', 'reason'])
        w.writerows(rejects)

    report = {
        'raw_rows': stats['raw_rows'],
        'edges_written': len(ordered),
        'rejected': len(rejects),
        'reject_reasons': dict(Counter(r[-1].split(':')[0] for r in rejects)),
        'ranges_kept': stats['ranges_kept'],
        'duplicates_merged': stats['duplicates_merged'],
        'remapped_versification': stats['remapped_versification'],
        'confidence': dict(Counter(e['confidence'] for e in ordered)),
        'same_book': sum(e['same_book'] for e in ordered),
        'cross_testament': sum(e['cross_testament'] for e in ordered),
        'reciprocal_edges': sum(e['reciprocal'] for e in ordered),
        'verses_covered': len({e['from_verse'] for e in ordered} | {e['to_verse'] for e in ordered}),
        'total_verses': len(index),
    }
    with open(REPORT_FILE, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    clean()
