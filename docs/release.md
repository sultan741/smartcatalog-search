# v0.1.0 release plan

1. Review PR #1 and the audit. Verify Python matrix, browser, Docker, wheel, sdist and dependency checks.
2. After owner approval, set the version to 0.1.0 and move the reviewed changelog entries into the dated release. Rebuild and recheck from the release commit.
3. Merge only with owner approval. Publish the release tag and PyPI artifacts only when authorized. Check project-name reservation and ownership with PyPI at that point. A 404 only establishes that there is currently no public listing.
4. Share a reproducible demo and invite third-party integrations. Record genuine issues or usage with permission.

Local package verification uses `python -m build` and `twine check --strict dist/*`. The default image contains a synthetic catalog. See [integration](integration.md) for running a public demo on existing hosting.
