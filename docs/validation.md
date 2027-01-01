# Validation report — 2027-01-01

Executed locally on Python 3.12.16/Linux:

- `pytest -q`: **47 passed**, 0 failures, 0.40 s. Two dependency deprecation warnings (anyio pytest integration and Starlette/httpx); no test failures.
- All ten requested example queries, exact expected product IDs against synthetic specifications.
- Rated versus maximum/engine power, TIG DC versus generic current, input versus output voltage, no apparent/active power conversion, unknown data exclusion, inclusive bounds, decimals, negative quantity rejection, reversed ranges, dynamic result counts.
- JSON/CSV import, malformed data, oversized bytes, duplicate IDs, NaN and boolean numeric rejection; REST routes and invalid parameters. Data strings stay data; the demo renders with textContent.
- `python examples/integration.py`: returned g8 with rated_power/category evidence.
- `python -m compileall -q src`: passed before the final parser fix; pytest imports the final parser successfully.
- Wheel built successfully with `pip wheel --no-deps --no-build-isolation .`.
- Microbenchmark: see [benchmark.json](benchmark.json). Five searches per synthetic size, one query, single process, no concurrent load. The first call can include parser startup; numbers are not a production SLA.

## Errors found and corrected

- Attribute labels leaked into fallback text matching; removed recognized labels.
- English range connector `from` remained a required text token; classified as grammar.
- Numeric battery phrase left a stray text token; removed the consumed phrase.
- Multiple power predicates selected an earlier label; use the nearest preceding compatible label.
- Negative quantities could be read as positive; reject explicit negatives.
- Generic current label could override a more specific TIG DC label; prefer longer aliases ending at the same position.

## GitHub Actions verification

[CI run 53143264587](https://github.com/sultan741/smartcatalog-search/actions/runs/53143264587) on code commit `f0b001e90eaac5b791935bfb7cae547d36623919`: all five jobs succeeded (Python 3.11/3.12/3.13 tests, Docker image build, Chromium browser smoke).

Browser checks at 1440×900 and 390×844: submit generator query, verify one result; submit stabilizer query, verify two results; no JavaScript page errors and no horizontal document overflow. This is an automated smoke check, not a visual design or accessibility audit. See examples/check_ui.py and CI logs.

Local Chromium execution was blocked by an absent executable and failed download. The checks were completed on GitHub Actions instead. Docker was also unavailable locally and built successfully in CI.

## Remaining limits

No production concurrent load, external relevance evaluation, accessibility audit, security audit or real-user trial performed. Alpha coverage is finite and domain extensions need independent fixtures.

Release status: tested, reviewable alpha. Maintainer approval, broader language regression cases and independent integrations remain before v0.1.0 release. Main has not been merged and no application or package release was submitted.

For the release candidate, see [stage 2 audit](audit-v0.1.0.md). The measurements above are historical alpha results.
