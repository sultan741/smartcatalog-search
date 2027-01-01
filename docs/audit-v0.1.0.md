# Stage 2 audit — v0.1.0rc1

Reviewed the existing PR starting at `81d084db685ad00f777ef75504d2c1eff536c03e`. This was a fresh code review within the project, not a third-party certification. The findings below use code inspection and reproducible inputs.

| Area | Finding and disposition |
| --- | --- |
| Fuel aliases | The reported double gasoline/gas classification was not reproduced in the checked revision. It extracted petrol but kept gasoline as a required lexical token. Bounded vocabulary matching consumes it once. Separate tests check the parsed fuel and exact hits, including petrol-only and dual-fuel products. |
| English from | An unbounded value became equality. Recognized from as an inclusive lower bound and preserved the stabilizer minimum-input interpretation. Ranges support units on both ends, with dimensional checks. |
| Boolean search | Terms such as without/or were lexical leftovers or overwrote the current category. The parser now evaluates independent OR clauses with deduplication and supports feature, fuel and category exclusion. Missing fuel/feature arrays do not establish absence. |
| Extensibility | Categories and dimensions were hard-coded, and custom numeric attributes were not consistently validated. A shared JSON configuration now defines vocabulary, dimensions, attribute labels and contextual defaults. |
| Unsupported syntax | Unsupported and empty queries could resemble an ordinary empty response or a broad search. Recognized incomplete and unsupported expressions raise a distinct 422. Unsupported natural-language meanings cannot always be identified. |
| Import | Custom non-finite numbers, duplicate JSON keys, malformed CSV shape and non-renderable Unicode were accepted or came through as unhandled errors. Added canonical validation to CSV, JSON, direct engine inputs and the adapter. |
| Rank and typo handling | Loose per-product fuzzy scores could return unrelated tokens despite a catalog-wide exact match. Exact tokens now win globally, spelling correction requires a unique one-edit match, and model numbers remain exact. |
| Service and package | Continued read-only API design. Demo renders text safely. The adapter only includes selected source columns. CLI now loads config and exposes the optional API extra cleanly. The sdist and wheel passed strict metadata checks in a clean environment. |

The initial packaging check found an invalid package-data entry after adding the adapter command. Corrected the entry and rebuilt both distributions. PyPI's project JSON and simple index returned HTTP 404 for the normalized name `smartcatalog-search` when checked. That confirms absence of a public listing at check time. Namespace reservations and ownership can only be verified through PyPI.

## Recorded checks

- Local regression suite: 75 passed on Python 3.12.16. Includes original examples, audit regressions, cross-industry constraints, ambiguity and negative controls, import validation, adapter and REST error distinctions. The local test environment emits two dependency deprecation warnings.
- Relevance: a separate, manually labeled evaluation set created for this audit. 28/28 exact SKU sets or expected 422-style rejections, with 22 true positives, zero false positives and zero false negatives. The set covers three synthetic industries and three public SvarExpert generator cards. It has no third-party assessor and does not estimate open-world accuracy. See [evaluation results](evaluation-results-v0.1.0rc1.json).
- Load: 900 loopback HTTP requests, mixed queries, 1 or 8 concurrent clients, one Uvicorn process, catalogs of 1,000 / 10,000 / 20,000 synthetic items. Zero errors. p95 at concurrency 8 was 20.98 / 150.68 / 275.30 ms respectively. These measurements do not account for public internet, production catalog size, or sustained peak traffic. See [raw metrics](load-results-v0.1.0rc1.json).
- Dependency audit: `pip check` passed. `pip-audit` reported no known advisories for the 14 resolved API runtime dependencies in [this environment](audited-api-dependencies.txt). The standard-library core has no runtime dependencies. The result is a snapshot, not an assurance for all allowable dependency versions.
- Browser, Docker, Python matrix, installation and dependency check have jobs in [PR checks](https://github.com/sultan741/smartcatalog-search/pull/1/checks). Browser coverage is limited to automated Chromium checks in two viewport sizes.

## Release judgment

Ready for maintainer review as a release candidate. Keep the supported query grammar explicit in the v0.1.0 notes. There is no full language interpretation, nested Boolean logic, reliable parsing of arbitrary unsupported phrasing, near-duplicate model matching, independent relevance study, sustained production load test or bundled embedding model. The inventory scanner is in-memory and the latency measurements show the cost at higher volume. Verify checks on the final commit and obtain owner approval before publishing.
