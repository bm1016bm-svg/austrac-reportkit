# Changelog

## 0.4.0 — 2026-08-28

- Added XSD 1.1 validation for the published AUSTRAC SMR v3.0 schema, including `xs:assert` evaluation.
- Added safe fetch/import/verification for the public AUSTRAC package with SHA-256 provenance and a reviewed archive pin.
- Added a local integration test that validates AUSTRAC's included sample document against the official schema.
- Added text, JSON and SARIF validation output, deterministic GFS linting and structural schema diffing.
- Added hardened GitHub Actions jobs for offline tests, wheel creation and official-schema verification.

This remains an alpha release with no reporting-platform pilot or evidence of real-world adoption.
