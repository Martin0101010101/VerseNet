import csv
import os

INPUT_FILE  = os.path.join(os.path.dirname(__file__), '..', 'data', 'cross_references.txt')
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'cross_refs_clean.csv')

def is_range(verse):
    return '-' in verse and '.' in verse

def clean():
    skipped_comments = 0
    skipped_ranges   = 0
    written          = 0

    with open(INPUT_FILE, 'r', encoding='utf-8') as infile, \
         open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as outfile:

        reader = csv.reader(infile, delimiter='\t')
        writer = csv.writer(outfile)

        writer.writerow(['from_verse', 'to_verse', 'votes'])

        for row in reader:
            if not row:
                continue
            if row[0].startswith('#'):
                skipped_comments += 1
                continue
            if row[0] == 'From Verse':
                continue
            if len(row) < 3:
                continue

            from_verse = row[0].strip()
            to_verse   = row[1].strip()
            votes      = row[2].strip()

            if is_range(from_verse) or is_range(to_verse):
                skipped_ranges += 1
                continue

            writer.writerow([from_verse, to_verse, votes])
            written += 1

    print(f"Done!")
    print(f"  Rows written:       {written:,}")
    print(f"  Ranges skipped:     {skipped_ranges:,}")
    print(f"  Comments skipped:   {skipped_comments:,}")
    print(f"  Output: {os.path.abspath(OUTPUT_FILE)}")

if __name__ == '__main__':
    clean()