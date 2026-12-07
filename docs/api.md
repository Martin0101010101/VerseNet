# API reference

FastAPI server at `http://127.0.0.1:8000` locally and <https://versenet-657723931017.us-central1.run.app> online. Interactive docs, where you can try every endpoint, are at `/docs` on either.

Verses are identified by **OSIS references** such as `John.3.16` or `1Kgs.22.17`.

## Pages

| Method | Path | Returns |
|---|---|---|
| GET | `/` | Reader with the focus graph (`read.html`) |
| GET | `/search` | Redirects to the reader. The separate search page was retired on 2026-11-17; `/search?q=Moses` opens the reader with the results for Moses |
| GET | `/arc` | Arc diagram (`arc_diagram.html`) |

## Reader and focus graph

| Method | Path | Returns |
|---|---|---|
| GET | `/api/chapter/{book}/{chapter}` | One chapter: every verse with its text and linked text, its number of strong cross-references (`strong`) and whether it is a key verse of the chapter (`key`); and `writers`, who the data traditionally credits with the chapter (`id`, `name`), empty for an anonymous psalm |
| GET | `/api/verses/{person\|place\|event}/{id}?offset=0&limit=150` | Every verse naming a person or place, or describing an event, in Bible order, one page at a time, with the `total` |
| GET | `/api/focus/{verse\|person\|place\|event}/{id}?k=9` | The few most relevant neighbours of one node, with the reason for each ([details](features/reader.md)). For a verse, `center.connectable` says whether a path can start from it (false when it names nobody but God and no verse it is cross-referenced with names anyone). For a verse, each cross-reference also carries `shared` (its words that the verse also uses) and `centerShared` (the verse's words that it uses), lower case, in text order. For a person, `center.wrote` lists the books traditionally credited to them (`book`, `title`, `chapters`, `of`, `first`) |
| GET | `/api/focus-rules` | The numbers the focus rules use |
| GET | `/api/define/{word}` | Dictionary entries for a word |

## Search and entities

| Method | Path | Returns |
|---|---|---|
| GET | `/api/search?q=Moses&verse_offset=0` | With `verse_offset`, only the next 50 verses of the same search. Otherwise: also `lead` (`names` or `verses`: which comes first on the page), `name_match` (`exact` or `fuzzy`), `suggest` (a "did you mean" word or null); each person carries `who`, `first` and `mentions`. Full-text matches across all node types, grouped by type, plus the true verse count. Also reports `engine` (`fulltext` or `basic`) and `verse_match` (`all`, `any`, `fuzzy`) |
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

## Path between two nodes

| Method | Path | Returns |
|---|---|---|
| GET | `/api/path?a=person:Ruth&b=person:David` | How the two are connected: cross-references between their verses (`cited`), the line of descent, the shortest connection through family and shared events, and the verses naming both; see [Reader and focus graph](features/reader.md) |

| GET | `/api/path-suggestions?a=person:ruth_2450` | Up to four well-known people that a chain reaches from `a`, nearest first, each with `summary`; an empty list where none is reached |

Each end is `type:id`, with type `person`, `place`, `event` or `verse`. A person or place may be given by slug or by name.

`POST /api/qa/ask` was removed on 2026-11-17; see [Q&A](features/qa.md).

## Feedback

| Method | Path | Returns |
|---|---|---|
| POST | `/api/feedback` | `{"sent": true}` once the message has been emailed on |

The body is JSON: `email` (the reader's, for a reply), `message` (up to 5,000 characters), `pictures` (up to three, each `{name, data}` with `data` as base64 or a `data:` address, at most 3 MB each, PNG, JPEG, GIF or WebP judged by the first bytes), and `page` (the address the reader was on). A field `website` is hidden from people; a request that fills it is refused. Answers: 400 with a message the reader can act on, 429 after five in an hour from one address, 502 when the mail server fails, 503 when the server has no mail settings (see [Deployment](guide/deployment.md)). Nothing is stored.

## Health

| Method | Path | Returns |
|---|---|---|
| GET | `/api/health` | `{"status": "ok", "neo4j": "connected"}`, or an error message if the database is unreachable or credentials are missing |
