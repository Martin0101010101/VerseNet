# API reference

FastAPI server at `http://127.0.0.1:8000`. Interactive docs, where you can try every endpoint, are at <http://127.0.0.1:8000/docs>.

Verses are identified by **OSIS references** such as `John.3.16` or `1Kgs.22.17`.

## Pages

| Method | Path | Returns |
|---|---|---|
| GET | `/` | Search engine (`search.html`) |
| GET | `/arc` | Arc diagram (`arc_diagram.html`) |

## Search and entities

| Method | Path | Returns |
|---|---|---|
| GET | `/api/search?q=Moses` | Full-text matches across all node types, grouped by type, plus the true verse count. Also reports `engine` (`fulltext` or `basic`) and `verse_match` (`all`, `any`, `fuzzy`) |
| GET | `/api/entity/person/{slug or name}` | Person profile with every relationship type discovered live, plus everyone sharing the name |
| GET | `/api/entity/place/{slug or name}` | Place profile, plus other places with the same name |
| GET | `/api/entity/event/{title}` | Event profile |
| GET | `/api/entity/book/{osisRef}` | Book profile |
| GET | `/api/entity/dictionary/{term}` | Dictionary entry |
| GET | `/api/schema/relationships` | Every relationship type in the database |

## Verses and cross-references

| Method | Path | Returns |
|---|---|---|
| GET | `/api/books` | The 66 books with order, chapter count and testament |
| GET | `/api/verse/{osisRef}` | One verse's text |
| GET | `/api/cross-refs/verse/{osisRef}` | Every cross-reference for one verse (below) |
| GET | `/api/cross-refs/books?min_votes=300` | Book-to-book totals for the arc diagram |
| GET | `/api/cross-refs/verses?min_votes=100` | Up to 1,000 strongest verse pairs |

### `GET /api/cross-refs/verse/{osisRef}`

| Parameter | Values | Default |
|---|---|---|
| `min_confidence` | `low`, `medium`, `high` | `low` |
| `direction` | `both`, `outgoing` (this verse → other), `incoming` (other → this verse) | `both` |
| `limit` | 1–500 | 50 |

Returns `404` if the verse doesn't exist.

```json
{
  "osisRef": "John.3.16",
  "verseText": "For God so loved the world…",
  "count": 2,
  "crossReferences": [
    {"osisRef": "Rom.5.8", "direction": "outgoing", "votes": 956, "confidence": "high",
     "isRange": false, "rangeEnd": null, "rangeSize": 1, "crossTestament": false},
    {"osisRef": "1John.4.9", "direction": "outgoing", "votes": 678, "confidence": "high",
     "isRange": true, "rangeEnd": "1John.4.10", "rangeSize": 2, "crossTestament": false}
  ]
}
```

## Q&A

| Method | Path | Returns |
|---|---|---|
| POST | `/api/qa/ask` | Graph-grounded answer with citations; see [Q&A](features/qa.md) |

## Health

| Method | Path | Returns |
|---|---|---|
| GET | `/api/health` | `{"status": "ok", "neo4j": "connected"}`, or an error message if the database is unreachable or credentials are missing |
