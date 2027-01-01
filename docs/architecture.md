# Architecture

The standard-library core validates a catalog against the active configuration and builds a per-product token set and catalog vocabulary. Each query is parsed into one or more clauses. Within a clause, category, feature, fuel, quantity and text conditions are conjunctive. The engine includes a product if at least one clause is satisfied, keeps the best explanation, and selects the top results. Missing quantities and unknown excluded features do not satisfy a condition.

`config.py` defines and validates vocabulary, units and category defaults. `query.py` consumes typed quantities and recognized phrases, with bounded query length and alternative count. `engine.py` filters, scores and ranks. `catalog.py` validates canonical data. `adapt.py` maps local vendor exports. `api.py` is read-only and optional, `cli.py` starts the local server, and the HTML demo renders catalog text as text.

The index lives in memory and filtering scans the catalog. Intersections and search are deterministic. Spelling fallback uses the catalog-wide vocabulary and exact tokens take precedence. An optional custom scorer receives matching candidates, so it cannot bypass predicates. There is no bundled model adapter. Future indexing and model work should be measured against the published evaluation baseline.
