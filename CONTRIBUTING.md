# Contributing

AUSTRAC ReportKit processes potentially sensitive regulatory-report data. Never commit real reports, customer details, credentials or production identifiers. Use synthetic fixtures only.

## Local verification

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
austrac-reportkit validate tests/fixtures/reports/valid.xml \
  --schema tests/fixtures/schema/smr-3-0-minimal-test.xsd
python -m pip wheel . --no-deps --wheel-dir dist
```

The fixture schema is synthetic and must not be used for a real filing.

## Official-schema verification

```bash
austrac-reportkit schema fetch --destination vendor/austrac/smr-v3.0
python -m unittest discover -s tests -p test_validator.py -v
```

The official package is not committed. If its release pin fails, follow the review procedure in [docs/official-schema.md](docs/official-schema.md); do not bypass the mismatch.

The same check is available from the repository's manually triggered **Official Schema Verification** workflow. It is separate from required CI because the AUSTRAC host is an external dependency.

## Pull-request checklist

- Add or update tests for behavioural changes.
- Keep diagnostics generic; never echo XML values or raw parser messages.
- Preserve offline validation and the schema-directory sandbox.
- Update `README.md` and `CHANGELOG.md` for user-visible changes.
- Pin GitHub Actions to verified full commit SHAs.
- Do not describe pre-upload success as AUSTRAC acceptance or compliance certification.
