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

## Not completed / blocked

- Desktop/mobile browser smoke script exists at examples/check_ui.py. Execution failed: Playwright browser absent; system Chromium wrapper points to a missing executable; browser installation download failed. **No visual or browser pass claimed.** Static responsive CSS and REST responses are not substitutes for this check.
- Docker binary unavailable locally; image build is delegated to the configured CI job and is not yet a recorded pass.
- Python 3.11/3.13 tests require CI. CI results must be inspected after PR creation.
- No production load, external relevance evaluation, accessibility audit, security audit or real-user trial performed.

Release status: reviewable alpha, not yet approved v0.1.0. Maintainer approval, green CI, real browser checks and broader language regression cases are required before release.
