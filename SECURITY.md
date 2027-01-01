# Security policy

Only the latest alpha branch is currently maintained; no production security guarantee. Report vulnerabilities through GitHub private vulnerability reporting if enabled. If unavailable, open a minimal issue requesting a private channel without exploit details or sensitive data. Maintainers should enable private reporting before the public release.

Imports accept only bounded JSON/CSV data offline. No user-supplied path, URL, shell code or archive is accepted by the HTTP API. The demo has no upload/write routes. Render returned strings with safe text APIs. For public deployment add TLS, authentication where needed, connection/request/time limits and reverse-proxy resource controls. Run as an unprivileged user. Query bounds do not replace rate limiting. Never commit secrets, production server configuration or real customer data.

The catalog API returns product metadata. Use the export adapter or remove private fields before serving. The application does not implement rate limiting or authentication. Put a public demo behind a proxy with explicit limits. The release workflow checks known vulnerability advisories for the resolved API runtime dependencies. See [the audit](docs/audit-v0.1.0.md) for the scope of the tests.
