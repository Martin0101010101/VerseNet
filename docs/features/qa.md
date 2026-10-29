# Graph-grounded Q&A

The search page has a question box, backed by `POST /api/qa/ask`. It answers questions such as *"How is Moses connected to Jesus?"* by **retrieving evidence from the graph first** and then composing an answer in which every finding cites a verse, an entity or a path.

:::{note}
Answers are composed by rules in `server.py` (`_compose_answer`) from the retrieved evidence. No external language model is called, so nothing can be invented beyond what the graph returns.
:::

## Pipeline

1. **Intent routing.** The question is classified as `entity_lookup`, `thematic_lookup`, `path_lookup` or `mixed`.
2. **Retrieval.** Cypher templates pull matching verses, entity facts, and shortest paths between two people (up to `maxHops`).
3. **Scoring.** Each citation gets a score, shown as `strong`, `moderate` or `weak` evidence with a one-line explanation.
4. **Answer.** A summary, key findings with citation IDs, a limitations note, and an overall confidence.
5. **Fallback.** When evidence is too thin, it returns a low-confidence "insufficient evidence" answer instead of guessing.

## Request

```json
{
  "question": "How is Moses connected to Jesus?",
  "filters": {"testament": "both", "books": [], "entityTypes": ["Person", "Place", "Event", "Verse"]},
  "maxSources": 8,
  "maxHops": 2
}
```

| Field | Limits |
|---|---|
| `question` | 5–500 characters |
| `maxSources` | 3–20 |
| `maxHops` | 1–4 |

## Safeguards

- **Rate limit:** 30 requests per minute per client by default (`VERSENET_QA_RATE_LIMIT_*` in `.env`)
- **Lowercase fallback:** "how is moses connected to jesus" still resolves the names
- **Path failures don't crash the answer:** a failed `shortestPath` query is skipped, not fatal

## Tests

`tests/test_api.py` covers a successful answer with citations, the insufficient-evidence fallback, the rate limit (`429`), the lowercase fallback, and `shortestPath` failure handling.

## Limitations

- Keyword retrieval scans verse text directly, which is fine at 31,102 verses but would need a full-text index to scale.
- Answers are template-based, so they read more mechanically than an LLM's would.
