# Validation for v0.1.0

New release regressions cover shared quantities for fuel alternatives in both word orders, independent complete clauses, covering a stabilizer operating point and an interval, missing and inverted bounds, converted range endpoints, strict/exclusive comparisons at boundaries and explicitly unsupported or contradictory predicates. These use small controlled product fixtures so false positives are visible.

The existing 28-query evaluation is separately maintained in examples/evaluation.json and remains a sample of the documented grammar. It does not measure open-world relevance or the completeness of any store catalog. Existing alpha/RC performance reports are historical. The final package uses no runtime dependencies for the Python core.

[CI on main](https://github.com/sultan741/smartcatalog-search/actions/workflows/ci.yml?query=branch%3Amain) covers Python 3.11–3.13, the Docker image, Chromium desktop and mobile, static browser demo, Python distributions and an installed API dependency audit. The release workflow checks the provenance of the published tag and verifies downloaded distributions by checksum before testing installations.
