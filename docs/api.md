# REST API

Start `smartcatalog examples/catalog.json`. OpenAPI: `/openapi.json`; interactive Swagger: `/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | / | Interactive demo |
| GET | /health | Status and catalog size |
| GET | /search?q=...&limit=20 | Search, limit 1–100, query 1–500 chars |

```sh
curl -G http://127.0.0.1:8000/search --data-urlencode 'q=generator 8 kw'
```

200: `{ "query": {"category":"generator", "constraints":[{"attribute":"rated_power","op":"eq","value":8.0}], ...}, "total":1, "hits":[{"product":{...},"score":2.0,"reasons":[...] }], "method":"rules+lexical" }` (illustrative, not literal JSON).

`total` counts all matches before limit; hits are deterministic, with id as final tiebreaker. Scores are heuristic, not confidence probabilities. 422 means invalid query/limit/range. There is no catalog upload endpoint or public mutation API. To integrate in an existing FastAPI service, call `create_app(products)` or use SearchEngine directly. Import JSON/CSV offline using `load_catalog(bytes, format)`; restart to replace the catalog.

OR queries add `query.alternatives` (an array containing every parsed clause) and a one-based `hit.clause` for each returned product. Multiple matching clauses still return one hit per ID. An unsupported or incomplete expression is a 422 with `{"detail":{"code":"unsupported_query","message":"..."}}`. A valid expression with no matches is a successful 200. Configure `create_app(products, config=config)` for a custom catalog.

## 0.1.1 candidate additions

GET /search accepts `offset` (0–50000, default 0) alongside `limit` (1–100)
and optional `stock_status` (`in_stock`, `out_of_stock`, `preorder`, `unknown`).
The response keeps `query`, `total`, `hits`, and `method`, and adds `offset`,
`limit`, and `next_offset` (null at the end). Follow the returned offset to
collect all matches. Ordering is deterministic using the product ID as the
last key. Use a single catalog generation and an identical query/filter when
reading multiple pages. A reload can shift offsets.

An entire query matching a normalized ID, UID, SKU, article, or model uses the
exact identifier index. Shared exact values return all matching products
in stable order. Supply availability as an API filter for exact identifier
search. The optional filters and result keys do not alter existing callers'
parameter names or result structure.
