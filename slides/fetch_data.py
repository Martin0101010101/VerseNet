"""
Fetch the real data the slides draw, and save it to slides/data.json.

Why this exists (2026-12-07):
    The pictures in the final presentation (the "everything" graph of John 3:16,
    the nine nodes VerseNet chooses, the shared words of Matthew 27:35, the line
    from Ruth to David) are drawn by build_slides.py from real answers of the API,
    not from numbers typed by hand. This script asks the API once and keeps the
    answers, so the deck can be rebuilt later without a database.

Usage, from the project root, with the local API running:
    python slides/fetch_data.py                  # http://127.0.0.1:8000
    python slides/fetch_data.py --online         # the deployed site (Aura has
                                                 # only cross-references with 3+ votes,
                                                 # so its counts are smaller)
Then: python slides/build_slides.py
"""
import argparse
import json
import pathlib
import urllib.parse
import urllib.request

ONLINE = "https://versenet-657723931017.us-central1.run.app"
OUT = pathlib.Path(__file__).with_name("data.json")


def get(base, path):
    with urllib.request.urlopen(base + path, timeout=30) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--online", action="store_true")
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    base = ONLINE if ap.parse_args().online else ap.parse_args().url

    focus = get(base, "/api/focus/verse/John.3.16?k=9")
    every = get(base, "/api/cross-refs/verse/John.3.16?limit=500")
    matt = get(base, "/api/focus/verse/Matt.27.35?k=9")
    path = get(base, "/api/path?" + urllib.parse.urlencode(
        {"a": "person:Ruth", "b": "person:David"}))

    data = {
        "source": base,
        "john316": {
            "text": focus["center"]["text"],
            "candidates": focus["meta"]["candidates"],
            "totalCandidates": focus["meta"]["totalCandidates"],
            "chosen": [{k: n.get(k) for k in ("type", "id", "label", "reason", "group")}
                       for n in focus["nodes"]],
            "links": [{"source": l["source"], "target": l["target"]}
                      for l in focus["links"]],
            "everyCrossRef": [{"osisRef": c["osisRef"], "votes": c["votes"]}
                              for c in every["crossReferences"]],
        },
        "matt2735": {
            "text": matt["center"]["text"],
            "refs": [{"id": n["id"], "reason": n["reason"], "shared": n.get("shared", [])}
                     for n in matt["nodes"] if n["type"] == "verse"],
        },
        "ruthDavid": [p for p in path["paths"] if p["kind"] == "descent"][0],
    }
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    j = data["john316"]
    print(f"John 3:16: {j['totalCandidates']} candidates, {len(j['chosen'])} chosen, "
          f"{len(j['everyCrossRef'])} cross-references")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
