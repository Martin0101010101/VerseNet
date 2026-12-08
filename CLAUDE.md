# VerseNet: notes for Claude

This file is the handoff from the long chat session in which the reader was built
(2026-11-16 to 2026-11-20). That conversation does not come with you; this file and the
logs it points to are what carries over. Read the logs before changing anything.

## Read first

| File | What it holds |
|---|---|
| `docs/devlog.md` | The formal log, newest first: every change, each fault with what was seen, the cause, the fix, and what was measured. Rounds 1 to 7 of "using it as a reader would" are under 2026-11-17 and 2026-11-18; 2026-11-20 is the first look at the page by eye |
| `docs/devlog-personal-zh.md` | Martin's personal log, in Chinese with English mixed in. The original |
| `docs/devlog-personal.md` | A faithful English translation of the personal log, for his professor |
| `docs/features/reader.md` | How the reader works and every rule of the focus graph, with the numbers |
| `docs/features/search.md` | How search behaves |
| `docs/tools.md` | What each script in `tools/` is for, and the order to run the repairs in |
| `docs/api.md`, `docs/guide/` | Endpoints, architecture, getting started, deployment |

## What this is

Martin's senior project at Calvin University: a knowledge graph of the Bible in Neo4j
(about 44,000 nodes: Verse, Person, Place, Event, Dictionary and others; 343,555
cross-references from OpenBible.info with reader votes), and a reader on top of it.
The left side is the text (King James Version). The right side is a "focus graph": about
nine connections of whatever is selected, chosen by rules. Private use, not public.

The part Martin cares about most is the choosing. His words: it must not filter out a pile
of junk, and each kind of node has its own rules.

## Where things are

| Path | What |
|---|---|
| `src/cross_reference/api/server.py` | FastAPI app: pages, chapter, search, verse lists, path, define |
| `src/cross_reference/api/focus.py` | The rules of the focus graph. All the thresholds are constants at the top |
| `src/cross_reference/api/feedback.py` | "Send feedback": checks a reader's message and pictures and emails them on. Settings only from environment variables |
| `src/cross_reference/api/paths.py` | "Connect to…": how two nodes are joined |
| `src/cross_reference/viz/read.html` | The reader. One file, script inside, no build step |
| `src/cross_reference/viz/arc_diagram.html` | The arc diagram of cross-references between books |
| `tests/` | `python -m unittest discover -s tests -t .` Currently 164 tests. `tests/test_page.py` runs `tests/page_tests.js` in Node (28 checks of the page's own functions) and skips it if Node is missing |
| `tools/check_all.py` | The full check through the API: every person, place and event that can be opened, every verse list, a search for every name. Read-only |
| `tools/fix_*.py` | One repair per fault found in the base data. Preview by default, `--apply` to change, `--aura` for the online database, a backup file each time, safe to run twice |
| `docs/` | Jupyter Book, published to GitHub Pages on push |

## Running it

Windows, PowerShell, from the project root.

```powershell
.venv\Scripts\activate                                   # Python 3.13: the API and the tests
uvicorn src.cross_reference.api.server:app --reload      # http://127.0.0.1:8000
python -m unittest discover -s tests -t .
python tools/check_all.py                                # about two minutes; needs the local API running
```

- The docs use a second environment: `.venv312\Scripts\activate`, then `jb build docs/`.
  Jupyter Book does not work on Python 3.13.
- Local data is Neo4j Desktop (credentials in `.env`). The online copy is AuraDB Free
  (`.env.aura`), trimmed to cross-references with 3 or more votes.
- Online: Cloud Run, project and service both `versenet`, region `us-central1`,
  https://versenet-657723931017.us-central1.run.app

```powershell
gcloud run deploy versenet --source . --region us-central1 --allow-unauthenticated --env-vars-file cloudrun.env.yaml
python tools/check_all.py --online                       # about 25 minutes
```

## How Martin wants to work

- **Deploy once a day, not after every change.** Work and look locally; in the evening run
  the full check, deploy, commit and push together. He said deploying each time wastes his time.
- **Reply to him in Chinese with English mixed in**, in bullets, key terms in bold, short.
  When he does not follow something, explain it with a concrete example, not a shorter summary.
- **Every change goes in `docs/devlog.md`**: what was seen, the cause, the fix, what was
  measured, and what was not done. Then the same story in his voice in
  `docs/devlog-personal-zh.md`, and its translation in `docs/devlog-personal.md`.
  When a script is mentioned, say what it is for.
- **Keep the repository clean.** Backups written by the repair scripts stay out of git
  (`.gitignore` covers them). Remove files with `git rm`.
- **Secrets.** Do not print or repeat the contents of `.env`, `.env.aura` or
  `cloudrun.env.yaml`. Martin types passwords himself. The Aura password once pasted into a
  chat was changed on 2026-11-30 with `tools/change_aura_password.py`, which he runs in his
  own terminal (the Aura console cannot change it).
- He will show the project to his professor only when it is close to finished.

## How the work has been done (keep to this)

- **The database fetches candidates; Python chooses.** Rules live in `focus.py` and
  `paths.py` as plain functions with tests, not inside Cypher.
- **Check on all the data before calling something done.** Five faults in the base data and
  most of the wrong rules were found by asking one question of every node, never by reading
  examples. `tools/check_all.py` exists for this.
- **Say what was not verified.** For six rounds the page was changed without once being seen
  (screenshots failed), and seven visible faults had built up. If something was checked only
  by tests, or only on a sample, write that.
- **Measure before adding.** Several ideas were dropped after counting (verb forms in the
  dictionary: 0.4% gain, many wrong; a wider typo match: 799 junk verses).
- **When a number in the log turns out wrong, correct the old entry and say so.**
- A change to a rule usually needs: the constant and function in `focus.py`, a test, the
  "How it works" text in `read.html` (it reads its numbers from `/api/focus-rules`), a title
  in `GROUP_TITLE` if it is a new group, and `docs/features/reader.md`.

## State on 2026-12-02

- Online: everything is deployed (revision `versenet-00028-4kh`, 2026-12-02: the writers, the
  words a verse shares with each cross-reference, three first-visit hints, and "Connect to…"
  offered only where a path can start, with suggestions, a verse being joined also through the
  verses it is cross-referenced with), with the new Aura password and
  `Cache-Control: no-cache` on the pages. The site was down for some days before that:
  the Google Cloud billing account had closed and the Aura instance had paused. How it was
  found and fixed is in `docs/devlog.md` and `docs/guide/deployment.md` ("If every address answers 503").
- **Working from Claude Code now**, not claude.ai: Claude runs the tests, the local API
  (`.claude/launch.json`, name `api`), `check_all.py`, `gcloud` and git itself, and looks at
  pages in the browser. Ask before deploying, committing, pushing or changing data.
  Martin still types every password himself.
- **Watch**: `.github/workflows/keep-alive.yml` asks `/api/health` once a day so Aura does
  not pause. Not yet known whether Aura counts that as use. If the instance pauses anyway
  (its address stops resolving: "DNS name does not exist"), it does not work.
- **Open**
  - **A research question since 2026-12-01: is the focus graph decoration?** Martin thinks the
    picture adds little to the list under it. Proposed and not decided: give the picture an
    axis, one per kind of node (verse: order of the Bible; event: time; place: map; person:
    generations). Measured on all 31,102 verses: the cross-references of a graph are near
    (own book, 7 times chance) and far (other testament, half of chance); one-directional
    graphs like Psalm 23:1 are only 28%. Whether a reader learns more from it is not measured
    and needs people. The numbers are in `docs/devlog.md`. The first thing built from it: the shared words
    marked under each cross-reference (`focus.shared_words`).
  - **To do, asked by Martin on 2026-12-04 (not started)**
    - **A graph for a range, not one verse**: a passage, a chapter or a whole book (all of
      Genesis). Raised by Professor Araújo as part of a private workspace. Showing every node
      and connection of a range is too much, so it needs its own rule for choosing. Measure
      first: how many candidates a passage, a chapter and a book have, and how often a range
      as a whole points at the same place. Accounts (open to everyone) come after this.
      **Measured on 2026-12-04** (see the dev log): the middle chapter has 118 cross-references
      to 74 other chapters. Against shuffled links: three verses pointing at one chapter is
      mostly chance (87% real, 54% shuffled); five or more is not (51% against 16%; Matthew 27
      at Mark 15 with 22 verses against 4). So a count must be set against what the target
      would receive anyway, for passages, chapters and books alike. The place score (count x
      share) ranks a range's people well. **But Martin asked for what is inside a range, not where
      it points: do only that for now.** Inside: 85% of chapters have 20 nodes or fewer and can
      be drawn whole; books must be chosen from (Genesis 584); the top 15 by the place score stay
      connected. The outward counts below are kept for later. A rule tried (not built): surprise
      (links − expected) ÷ √expected of 7 or more, from 3 or more verses of the range: chapters
      86% against 5.8% by chance. Still to solve: own book apart from others; short ranges
      (Psalm 23 loses John 10).
    - **The range graph was built and then set aside on 2026-12-04, uncommitted**: it is in
      `git stash` ("Range graph for a chapter or a book"); `git stash pop` restores it (it also
      edits the dev logs, so expect to merge those by hand).
    - **Send feedback: built 2026-12-04, deployed 2026-12-06 (revision `versenet-00029-jqg`).**
      Email, message, up to 3 pictures (attach or paste), `POST /api/feedback`, `feedback.py`.
      **Sends through Resend**; `.env` and `cloudrun.env.yaml` both set, a test email received
      locally and `sent: true` online. `FEEDBACK_FROM` is required with Resend (see
      `docs/guide/deployment.md`). His address must never be written in the page or the repository.
  - **Final presentation, 2026-12-08 (8 minutes)**: `slides/script.md` is the talk (7 parts, about 7 minutes, with answers for the questions); `slides/build_slides.py` makes the 7-slide `slides/VerseNet-final.pptx` from `slides/data.json` (`slides/fetch_data.py`) and reads its speaker notes from `script.md`. Built from the live site's data (`fetch_data.py --online`; John 3:16: 68 candidates, as the demo shows). Deployed revision `versenet-00030-6ts` (2026-12-07): the search box hint has no Chinese. Revision `versenet-00031-tn5` (2026-12-08): the arc diagram's cross-testament button is "New → Old" (it was "Old → New", the other direction).
  - A real phone has never been tried. The narrow layout was only seen in 390-pixel frames on a laptop.
  - The claude.ai chat that holds the old Aura password was shared by link; Martin should unshare it.
  - `docs/report.md`, the project report, was rewritten on 2026-12-01 (the four success
    criteria kept as agreed). Not yet read by the advisor. The course book's citation was
    changed to Schuurman (2013) from Claude's knowledge: Martin to confirm against the book.
  - A Chinese text (和合本) beside the English has been raised twice and not decided. It needs data.
- **Questions for his professor, not to be settled alone**
  - The Dictionary nodes are linked to nothing.
  - The events are the Theographic data of 2025-04-26 (416; built from 2023-12-15, 21 added
    on 2026-11-30 with `tools/fix_missing_events.py`). The passion, resurrection, Esther, Ezra
    and Nehemiah exist only in the source's November 2026 version, which also changes 220
    details of the events already here. Martin chose not to take it for now.
  - "Rahab" and "Rachab" are two person nodes. Not merged.
  - The patriarch's node is named "Israel" (title "Jacob (Israel)") and is also used for the
    nation, so it turns up beside many people.
  - Of 946 pairs among 44 well-known people, a chain, a shared verse or a cross-reference
    joins 46%. The rest have nothing in the data.
  - Writers (`WROTE`, 1,132 of 1,189 chapters) are shown everywhere as "traditionally
    attributed". A draft, from Claude's own knowledge and not checked against sources, to
    discuss whether some deserve a firmer label: (1) the book names its writer: Paul's 13
    letters, James, 1–2 Peter, Jude, Revelation, most prophets, Nehemiah, Proverbs, Song,
    psalms with headings; (2) the person is in the book but the writing is tradition: Genesis
    to Deuteronomy, Joshua, Daniel, Ezra, Ecclesiastes, Jonah, Lamentations; (3) anonymous:
    Judges, Ruth, Samuel, Kings, Chronicles, Esther, Job, the Gospels, Acts, Hebrews, 1–3 John.
