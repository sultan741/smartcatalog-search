# Roadmap

The [30-day plan](docs/community.md#следующие-30-дней--next-30-days) prioritizes early feedback, integrations and larger relevance fixtures. Upcoming work should improve parsing where actual queries fail and measure the performance of a candidate index. Local model reranking remains optional and should be evaluated separately from strict filters.

Later work may include versioned schema migration, catalog refresh without restarting, and adapters for external search backends.

The 0.1.1 candidate needs a new controlled catalog comparison before production adoption. Compare on one fingerprinted snapshot, pre-agreed expectations and matched transport/concurrency. Track precision, recall, nDCG@5, exact identifiers, and technical false positives separately.
