"""
Check every focus graph the reader can show, through the API.

Why this exists (2026-11-17):
    Four times in two days a rule that looked right on a handful of examples
    was wrong on the full data: the 5-vote floor, the place score, the event
    dates in Acts, and 273 places that had lost their verses. Each was found
    by asking for every graph and counting. This script does that in one command.

What it does:
    1. reads every chapter and collects each name that is a link in the text
       (the names a reader can select);
    2. asks for the focus graph of every such person and place;
    3. walks from event to event (through people, "before and after", larger
       and smaller events) and asks for the focus graph of every event it reaches;
    4. asks for the verse list of every person, place and event it checked, and
       compares its length with the number the focus graph shows ("Named in 896 verses");
    5. counts the verses each chapter marks as its most cross-referenced;
    6. searches for the name of every person and place it checked, and looks for
       that person or place among the results (skip with --no-search);
    7. with --verses, also asks for the focus graph of every verse (slow).

It only reads. It needs nothing but Python: no database password, no packages.

A run FAILS (exit code 1) when it finds something that is always a fault:
    - a request that does not answer 200 (a name in the text with no node, a crash)
    - a person or place that opens with no nodes at all
    - a graph that contains its own centre, or the same node twice
    - a node with no reason, or a link between nodes that are not shown
    - an event "before" that is later than the event, or "after" that is earlier
    - a verse list whose length is not the number shown under the title
    - a chapter that marks more key verses than the rule allows, or a weak one
    - a person or place that a search for its own name does not find
Everything else is printed for a person to judge: how many nodes the graphs
show, the slowest requests, and how many before/after steps are uneven.

Usage, from the project root:
    python tools/check_all.py                    # the local API, http://127.0.0.1:8000
    python tools/check_all.py --online           # the deployed site
    python tools/check_all.py --url https://...  # any other address
    python tools/check_all.py --verses           # also all 31,102 verses (several minutes)
    python tools/check_all.py --limit 200        # a quick run: the first 200 of each kind
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

try:  # lets Python verify the certificate on Windows; not needed for the local API
    import _certs  # noqa: F401
except Exception:  # pragma: no cover
    pass

LOCAL = "http://127.0.0.1:8000"
ONLINE = "https://versenet-657723931017.us-central1.run.app"
LINK = re.compile(r"\]\(\[?/(person|place)/([^)\s]+)\)")
EVENT_SEEDS = ["Creation of all things", "Reign of David", "Lifetime of Adam", "Birth of Jesus"]


def get(base: str, path: str, tries: int = 3):
    """(status, data, seconds). status 0 means the request could not be made."""
    url = base + path
    last = (0, None, 0.0)
    for attempt in range(tries):
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return response.status, json.loads(response.read().decode("utf-8")), time.perf_counter() - start
        except urllib.error.HTTPError as error:
            if error.code < 500:
                return error.code, None, time.perf_counter() - start
            last = (error.code, None, time.perf_counter() - start)
        except Exception:
            last = (0, None, time.perf_counter() - start)
        time.sleep(1 + attempt)   # a sleeping server needs a moment to wake
    return last


def quote(value: str) -> str:
    return urllib.parse.quote(str(value), safe="")


def year_of(start):
    """-1066 from '-1066', 33 from '0033-05-15'. Same rule as focus.event_year."""
    text = str(start if start is not None else "").strip()
    sign = -1 if text.startswith("-") else 1
    digits = ""
    for ch in text.lstrip("+-"):
        if not ch.isdigit():
            break
        digits += ch
    return sign * int(digits) if digits else None


def faults_in(kind: str, node_id: str, data: dict) -> list:
    """Things that are wrong in any focus graph."""
    found = []
    center = data.get("center") or {}
    nodes = data.get("nodes") or []
    keys = [f"{n.get('type')}:{n.get('id')}" for n in nodes]
    if f"{center.get('type')}:{center.get('id')}" in keys:
        found.append("contains its own centre")
    if len(set(keys)) != len(keys):
        found.append("same node twice")
    if any(not n.get("reason") for n in nodes):
        found.append("a node has no reason")
    shown = set(keys)
    if any(l.get("source") not in shown or l.get("target") not in shown for l in data.get("links") or []):
        found.append("a link joins nodes that are not shown")
    if len(data.get("edges") or []) != len(nodes):
        found.append("edges and nodes differ in number")
    if kind in ("person", "place") and not nodes:
        found.append("opens with no nodes")
    if kind == "event":
        here = year_of(center.get("startDate"))
        for n in nodes:
            there = year_of(n.get("startDate"))
            if here is None or there is None:
                continue
            if n.get("rel") == "BEFORE" and there > here:
                found.append(f"'before' is later: {n.get('id')}")
            if n.get("rel") == "AFTER" and there < here:
                found.append(f"'after' is earlier: {n.get('id')}")
    return found


def bucket(n: int) -> str:
    return "0" if n == 0 else "1-2" if n <= 2 else "3-6" if n <= 6 else "7+"


class Report:
    def __init__(self):
        self.failures = []      # (kind, id, what)
        self.sizes = {}         # kind -> {bucket: count}
        self.times = {}         # kind -> [(seconds, id)]
        self.checked = {}       # kind -> count

    def add(self, kind, node_id, status, data, seconds):
        self.checked[kind] = self.checked.get(kind, 0) + 1
        self.times.setdefault(kind, []).append((seconds, node_id))
        if status != 200 or data is None:
            self.failures.append((kind, node_id, "no answer" if status == 0 else f"HTTP {status}"))
            return
        size = bucket(len(data.get("nodes") or []))
        self.sizes.setdefault(kind, {})
        self.sizes[kind][size] = self.sizes[kind].get(size, 0) + 1
        for what in faults_in(kind, node_id, data):
            self.failures.append((kind, node_id, what))


def run_all(base, kind, ids, workers, report, progress=True):
    """Ask for the focus graph of every id. Returns {id: data} for the ones that answered."""
    answers = {}

    def one(node_id):
        return node_id, get(base, f"/api/focus/{kind}/{quote(node_id)}")

    done = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for node_id, (status, data, seconds) in pool.map(one, ids):
            report.add(kind, node_id, status, data, seconds)
            if status == 200 and data is not None:
                answers[node_id] = data
            done += 1
            if progress and done % 500 == 0:
                print(f"    {kind}: {done:,} of {len(ids):,}", flush=True)
    return answers


def check_lists(base, kind, answers, workers, report):
    """The list behind "Named in N verses" must hold exactly N verses."""
    def one(node_id):
        return node_id, get(base, f"/api/verses/{kind}/{quote(node_id)}?limit=1")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for node_id, (status, data, seconds) in pool.map(one, list(answers)):
            report.checked["list"] = report.checked.get("list", 0) + 1
            report.times.setdefault("list", []).append((seconds, node_id))
            if status != 200 or data is None:
                report.failures.append(("list", node_id, "no answer" if status == 0 else f"HTTP {status}"))
                continue
            center = answers[node_id].get("center") or {}
            shown = center.get("verses" if kind == "event" else "mentions") or 0
            if data.get("total") != shown:
                report.failures.append(("list", node_id, f"list length differs from the number shown: {data.get('total')} and {shown}"))
            elif shown and not data.get("verses"):
                report.failures.append(("list", node_id, "list is empty"))


def check_search(base, kind, answers, workers, report):
    """Searching for a name must find everyone who has it (26 people are called Zechariah)."""
    group = "Person" if kind == "person" else "Place"
    by_name = {}
    for node_id, data in answers.items():
        center = data.get("center") or {}
        name = center.get("name") or center.get("label")
        if name:
            by_name.setdefault(name, []).append(node_id)

    def one(name):
        return name, get(base, "/api/search?q=" + quote(name))

    not_first = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for name, (status, data, seconds) in pool.map(one, list(by_name)):
            report.checked["search"] = report.checked.get("search", 0) + 1
            report.times.setdefault("search", []).append((seconds, name))
            if status != 200 or data is None:
                report.failures.append(("search", name, "no answer" if status == 0 else f"HTTP {status}"))
                continue
            found = [item.get("id") for item in (data.get("results") or {}).get(group) or []]
            for node_id in by_name[name]:
                if node_id not in found:
                    report.failures.append(("search", node_id, f"a search for its own name does not find it: {name}"))
            not_first += 1 if found and found[0] not in by_name[name] else 0
    return len(by_name), not_first


def read_chapters(base, workers, limit):
    """Every (book, chapter): the names linked in the text and the verse references."""
    status, books, _ = get(base, "/api/books")
    if status != 200 or not books:
        sys.exit(f"Could not reach the API at {base} (status {status}). Is it running?")
    seen, jobs = set(), []
    for book in books:
        if book["id"] in seen:
            continue
        seen.add(book["id"])
        jobs += [(book["id"], c) for c in range(1, int(book["chapterCount"]) + 1)]
    if limit:
        jobs = jobs[:max(1, limit // 20)]
    names = {"person": set(), "place": set()}
    verses, failed = [], []
    marks = {"chapters": 0, "verses": 0, "faults": []}   # the chapter's most cross-referenced verses
    status, rules, _ = get(base, "/api/focus-rules")
    most, least = ((rules or {}).get("keyVersesPerChapter"), (rules or {}).get("keyVerseMin")) if status == 200 else (None, None)

    def one(job):
        return job, get(base, f"/api/chapter/{quote(job[0])}/{job[1]}")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for (book, chapter), (status, data, _) in pool.map(one, jobs):
            if status != 200 or not data:
                failed.append(f"{book} {chapter}")
                continue
            keys = [v for v in data.get("verses") or [] if v.get("key")]
            marks["chapters"] += 1 if keys else 0
            marks["verses"] += len(keys)
            if most is not None and (len(keys) > most or any((v.get("strong") or 0) < least for v in keys)):
                marks["faults"].append(f"{book} {chapter}")
            for verse in data.get("verses") or []:
                verses.append(verse["osisRef"])
                for kind, slug in LINK.findall(verse.get("mdText") or ""):
                    names[kind].add(slug)
    return len(jobs), names, verses, failed, marks


def walk_events(base, seeds, workers, report, limit):
    """Follow event nodes from graph to graph until no new event turns up."""
    answers, seen = {}, set()
    queue = [s for s in seeds if s]
    while queue and (not limit or len(answers) < limit):
        batch = [t for t in dict.fromkeys(queue) if t not in seen]
        if limit:
            batch = batch[:limit - len(answers)]
        seen.update(batch)
        queue = []
        got = run_all(base, "event", batch, workers, report, progress=False)
        answers.update(got)
        for data in got.values():
            for node in data.get("nodes") or []:
                if node.get("type") == "event" and node.get("id") not in seen:
                    queue.append(node["id"])
    return answers


def uneven_steps(events: dict) -> list:
    """A's 'after' is B, yet B's 'before' is not A. Expected where two books tell a year in parallel."""
    uneven = []
    for title, data in events.items():
        after = next((n for n in data["nodes"] if n.get("rel") == "AFTER"), None)
        if not after or after["id"] not in events:
            continue
        back = next((n for n in events[after["id"]]["nodes"] if n.get("rel") == "BEFORE"), None)
        if not back or back["id"] != title:
            uneven.append((title, after["id"], back["id"] if back else None))
    return uneven


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default=LOCAL, help=f"address of the API (default {LOCAL})")
    parser.add_argument("--online", action="store_true", help=f"check the deployed site, {ONLINE}")
    parser.add_argument("--verses", action="store_true", help="also check every verse (several minutes)")
    parser.add_argument("--no-search", action="store_true", help="skip searching for every name")
    parser.add_argument("--workers", type=int, default=6, help="requests at the same time (default 6)")
    parser.add_argument("--limit", type=int, default=0, help="check only the first N of each kind (a quick run)")
    args = parser.parse_args()
    base = (ONLINE if args.online else args.url).rstrip("/")

    started = time.perf_counter()
    report = Report()
    print(f"Checking {base}")

    chapters, names, verses, failed, marks = read_chapters(base, args.workers, args.limit)
    print(f"  read {chapters - len(failed):,} of {chapters:,} chapters: {len(verses):,} verses, "
          f"{len(names['person']):,} people and {len(names['place']):,} places linked in the text")
    for chapter in failed:
        report.failures.append(("chapter", chapter, "did not load"))
    for chapter in marks["faults"]:
        report.failures.append(("chapter", chapter, "key verses break the rule"))
    print(f"  key verses: {marks['verses']:,} marked in {marks['chapters']:,} chapters "
          f"({chapters - len(failed) - marks['chapters']:,} chapters mark none)")

    people_ids = sorted(names["person"])[:args.limit or None]
    place_ids = sorted(names["place"])[:args.limit or None]
    people = run_all(base, "person", people_ids, args.workers, report)
    places = run_all(base, "place", place_ids, args.workers, report)

    seeds = list(EVENT_SEEDS)
    for data in people.values():   # the events people took part in
        seeds += [n["id"] for n in data.get("nodes") or [] if n.get("type") == "event"]
    events = walk_events(base, seeds, args.workers, report, args.limit)

    for kind, answers in (("person", people), ("place", places), ("event", events)):
        check_lists(base, kind, answers, args.workers, report)

    searched = None
    if not args.no_search:
        searched = [check_search(base, kind, answers, args.workers, report) for kind, answers in (("person", people), ("place", places))]

    if args.verses:
        run_all(base, "verse", verses[:args.limit or None], args.workers, report)

    print("\nHow many nodes the graphs show")
    print(f"  {'':8}{'checked':>9}{'none':>8}{'1-2':>8}{'3-6':>8}{'7+':>8}")
    for kind in ("person", "place", "event", "verse"):
        if kind in report.sizes or (kind in report.checked and kind != "list"):
            sizes = report.sizes.get(kind, {})
            print(f"  {kind:8}{report.checked[kind]:>9,}" + "".join(f"{sizes.get(b, 0):>8,}" for b in ("0", "1-2", "3-6", "7+")))

    if searched:
        print(f"\nSearch: {searched[0][0]:,} names of people and {searched[1][0]:,} names of places searched; "
              f"for {searched[0][1] + searched[1][1]} of them the first result is something else with a similar name")

    print("\nSpeed (seconds per request, with several running at once)")
    for kind, times in report.times.items():
        ordered = sorted(times)
        median = ordered[len(ordered) // 2][0]
        p99 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.99))][0]
        slowest = ", ".join(f"{name} {seconds:.1f}s" for seconds, name in ordered[-3:][::-1])
        print(f"  {kind:8} median {median:.2f}   99% under {p99:.2f}   slowest: {slowest}")

    scenes = [t for t, d in events.items() if not str(d["center"].get("duration") or "").upper().endswith("Y")]
    alone = [t for t in scenes if not any(n.get("rel") in ("BEFORE", "AFTER") for n in events[t]["nodes"])]
    uneven = uneven_steps(events)
    print(f"\nEvents: reached {len(events):,} by walking ({len(scenes):,} scenes, {len(events) - len(scenes):,} periods)")
    print(f"  scenes with no event before or after: {len(alone)}" + (f"  ({', '.join(alone[:5])})" if alone else ""))
    print(f"  uneven before/after steps: {len(uneven)}  (expected where two books tell the same year)")

    kinds = {}
    for kind, _, what in report.failures:
        label = what.split(":")[0]
        kinds[(kind, label)] = kinds.get((kind, label), 0) + 1
    print(f"\nFinished in {time.perf_counter() - started:.0f} seconds.")
    if not report.failures:
        print("RESULT: all checks passed")
        return
    print(f"RESULT: {len(report.failures)} FAULTS")
    for (kind, label), count in sorted(kinds.items(), key=lambda item: -item[1]):
        examples = [node_id for k, node_id, what in report.failures if k == kind and what.split(":")[0] == label][:5]
        print(f"  {count:>5}  {kind}: {label}   e.g. {', '.join(examples)}")
    sys.exit(1)


if __name__ == "__main__":
    main()
