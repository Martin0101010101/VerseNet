# Experiment: 3D Verse Universe (concept sketch)

**Status:** Experimental prototype, not part of the main VerseNet app. Built on 2026-09-27/28 for a meeting with Prof. Araújo.

## What it is
- `versenet_universe.html`: one self-contained page that shows all 31,102 KJV verses as stars, with 4 views you can switch between:
  - **Canon**: a helix in book order
  - **Time**: laid out by year
  - **Map**: placed by latitude/longitude of mentioned places
  - **Meaning**: TF-IDF -> LSA -> UMAP layout
- Gold lines show cross-references (votes >= 5, 85,599 links). Violet lines show possible "hidden connections".
- `build_universe_data.py`: the script that generated the embedded data.

## Known limitations
- Uses static Theographic JSON + `cross_refs_clean.csv`, **not** the live Neo4j database or the FastAPI backend.
- Showing all 31k verses at once is cluttered.
- The "Meaning" view only captures surface wording (TF-IDF on KJV English).
- The Map view only places verses that mention a place.
- The AI question box only works when opened as a Claude artifact; otherwise it falls back to keyword search.
- `build_universe_data.py` uses paths from the cloud environment where it was built (`theographic-bible-metadata/json/`, `/mnt/user-data/...`); update them before running locally.

## What is worth keeping
- The idea of the same verses arranged along several dimensions (canon, time, place, meaning), switchable in one view.
