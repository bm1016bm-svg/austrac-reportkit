# Examples

## Safe smoke test

The repository includes synthetic XML and a deliberately incomplete synthetic XSD. They test installation and output formatting only:

```bash
austrac-reportkit validate tests/fixtures/reports/valid.xml \
  --schema tests/fixtures/schema/smr-3-0-minimal-test.xsd
```

Expected status: `preupload_checks_passed`. This does **not** mean the XML is a valid production SMR.

To see a blocked result and machine-readable diagnostics:

```bash
austrac-reportkit validate tests/fixtures/reports/wrong-count.xml \
  --schema tests/fixtures/schema/smr-3-0-minimal-test.xsd \
  --format json
```

## Real generated reports

Fetch the official package, then point `--schema` to the path printed by the command:

```bash
austrac-reportkit schema fetch --destination vendor/austrac/smr-v3.0
austrac-reportkit validate path/to/generated-report.xml \
  --schema vendor/austrac/smr-v3.0/package/AUSTRAC-SMR-3-0/SMR-3-0.xsd
```

Do not add real reports to this directory. Run validation inside the organisation's approved data-handling environment.
