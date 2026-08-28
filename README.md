# AUSTRAC ReportKit

[![CI](https://github.com/bm1016bm-svg/austrac-reportkit/actions/workflows/ci.yml/badge.svg)](https://github.com/bm1016bm-svg/austrac-reportkit/actions/workflows/ci.yml)

Local XML/XSD pre-upload checks for engineering teams that generate AUSTRAC electronic reports.

```text
generate XML → validate locally → annotate CI → human review → upload
```

The current profile targets the **published SMR 3.0 electronic schema package** listed by AUSTRAC on 30 June 2026. It validates a report against the official XSD 1.1 schema downloaded from AUSTRAC, checks cross-field invariants, lints selected grounds-for-suspicion data-quality issues and emits text, JSON or SARIF.

This is not a filing portal, an SMR writer or a compliance product. It sends no report data to an external service and does not decide whether a report must be filed.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install .

austrac-reportkit schema fetch --destination vendor/austrac/smr-v3.0
austrac-reportkit validate report.xml \
  --schema vendor/austrac/smr-v3.0/package/AUSTRAC-SMR-3-0/SMR-3-0.xsd
```

The schema download must match the reviewed archive SHA-256 pinned in this release. If AUSTRAC changes the bytes at the same URL, ReportKit stops instead of silently trusting the new package.

## Why this narrower product

AUSTRAC's electronic specification says reporting entities are expected to download the schema and validate files before submission. It also says files must be well formed and schema-valid, while additional AUSTRAC validation still applies. The specification defines `SMR-3-0.xsd`, the namespace `http://austrac.gov.au/schema/reporting/SMR-3-0`, `<smrList>`, filename consistency and report-count consistency.

That creates a concrete integration job for teams producing XML. It does **not** prove there is a market: this repository has no real user or pilot yet. See [the adoption test](docs/adoption-test.md).

Primary sources, checked 28 August 2026:

- [AUSTRAC Online document library: public SMR v3.0 package](https://www.austrac.gov.au/industry-and-business/austrac-online/austrac-online-guides-and-resources/austrac-online-document-library)
- [AUSTRAC file-upload quick reference guide](https://www.austrac.gov.au/industry-and-business/austrac-online/austrac-online-guides-and-resources/austrac-online-quick-reference-guides-qrgs/qrg-how-submit-ttrs-or-smrs-through-file-upload)
- [AUSTRAC draft SMR XML Schema specification, May 2026](https://www.austrac.gov.au/sites/default/files/2026-05/Draft%20Suspicious%20matter%20report%20-%20XML%20Schema%20specification%20document%20-%20May%202026.pdf)
- [AUSTRAC suspicious matter report guidance](https://www.austrac.gov.au/industry-and-business/obligations-and-guidance/your-amlctf-program/reporting-us/suspicious-matter-reports)
- [AUSTRAC changes to transaction reporting from 1 July 2026](https://www.austrac.gov.au/changes-transaction-reporting-1-july-2026)
- [W3C XML Schema 1.1 specification](https://www.w3.org/XML/Schema)
- [`xmlschema` XSD 1.1 support](https://xmlschema.readthedocs.io/en/latest/features.html)

The document library now provides the SMR v3.0 ZIP publicly; no AUSTRAC Online login or application is required for that download. The official schema declares XSD 1.1 and uses assertions, so an XSD 1.0-only validator is insufficient. This repository fetches from a pinned official URL but does not commit the downloaded files because the page does not state redistribution terms or publish an independent checksum.

## Install

Requires Python 3.11 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install .
```

## Fetch and verify the official schema

```bash
austrac-reportkit schema fetch \
  --destination vendor/austrac/smr-v3.0
```

The command:

- accepts only the pinned `https://www.austrac.gov.au/...` package URL;
- requires the downloaded archive to match the reviewed SHA-256 recorded by this ReportKit release;
- rejects ZIP path traversal, symbolic links and oversized archives;
- records the archive and every extracted file's SHA-256 in `provenance.json`;
- prints the exact path to `SMR-3-0.xsd`.

Verify the cache later:

```bash
austrac-reportkit schema verify --destination vendor/austrac/smr-v3.0
```

AUSTRAC does not publish a checksum on the document-library page. The recorded hashes therefore detect local changes after download but are not independent publisher attestation.

If the AUSTRAC host is unreachable from a build network, download the ZIP from the official document-library page in a normal browser and import that exact file:

```bash
austrac-reportkit schema import path/to/official.zip \
  --destination vendor/austrac/smr-v3.0
```

## Validate a report

Use the schema path printed by `schema fetch`:

```bash
austrac-reportkit validate path/to/report.xml \
  --schema path/to/SMR-3-0.xsd
```

CI output:

```bash
austrac-reportkit validate report.xml \
  --schema SMR-3-0.xsd \
  --format sarif \
  --output reports/austrac-reportkit.sarif \
  --fail-on warning
```

PowerShell:

```powershell
austrac-reportkit validate report.xml `
  --schema SMR-3-0.xsd `
  --format json `
  --output reports\austrac-reportkit.json
```

Exit codes:

- `0`: the requested finding threshold was not reached;
- `2`: at least one diagnostic met `--fail-on`;
- argparse error: invalid command or unreadable configuration/input path.

`preupload_checks_passed` means only that this tool's configured checks found no issue. It is not an AUSTRAC acceptance result.

## Compare schema versions

```bash
austrac-reportkit schema-diff old.xsd new.xsd --format json
austrac-reportkit schema-diff old.xsd new.xsd --fail-on-change
```

The diff inventories named declarations and selected types, occurrence constraints and enumerations. It labels possible breaking changes for migration review. It is not a full XSD compatibility analyser.

## GitHub Actions

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) provides the required, repeatable signal:

- offline tests on Python 3.11 and 3.12, an installed-CLI smoke test and a downloadable wheel artifact.

[`official-schema.yml`](.github/workflows/official-schema.yml) is a deliberately separate manual integration workflow. It downloads the package from AUSTRAC, checks the pinned archive SHA-256, validates AUSTRAC's included sample with the official XSD 1.1 schema and uploads only `provenance.json` as evidence. It is not a required pull-request check because AUSTRAC availability is outside this project's control.

AUSTRAC timed out from the first GitHub-hosted run on 28 August 2026, matching the local automation environment. The browser-download plus `schema import` path remains the working fallback. A content-free record of the successful local official-sample validation is committed as [`docs/evidence/smr-v3.0-verification.json`](docs/evidence/smr-v3.0-verification.json).

Both workflows grant only `contents: read`, disable persisted checkout credentials and pin every action to an immutable commit SHA. A failed official-schema run can mean a code regression, an AUSTRAC outage or changed upstream bytes; inspect it rather than bypassing the pin.

## Inspect the supported profile

```bash
austrac-reportkit profile smr-3.0 --format json
```

The profile records the namespace, expected root, schema filename, publication status, effective date and official package URL. The earlier draft profile remains available explicitly as `smr-3.0-draft`.

## Checks in v0.4

- secure, size-limited UTF-8 XML/XSD parsing with DTD, entity loading and network access disabled;
- supplied-XSD 1.1 compilation and assertion-aware document validation with local includes sandboxed to the schema directory;
- profile root and namespace match;
- actual basename equals `<fileName>`;
- `<reportCount>` equals the number of `<smr>` elements;
- empty grounds-for-suspicion narrative;
- selected AUSTRAC guidance signals: all caps, placeholders, explicit TFN pattern, wallet address in narrative and possibly unexplained acronyms;
- text, versioned JSON and SARIF 2.1.0 output;
- structural XSD inventory diff.

Diagnostics never intentionally echo XML element values. Tests assert that planted customer identifiers, TFNs and wallet addresses do not appear in text, JSON or SARIF output.

## Use from Python

```python
from pathlib import Path
from austrac_reportkit import validate_report

result = validate_report(
    Path("report.xml"),
    Path("SMR-3-0.xsd"),
    profile_id="smr-3.0",
)
payload = result.to_dict()
```

## Test fixtures

`tests/fixtures/schema/smr-3-0-minimal-test.xsd` is a synthetic XSD 1.1 subset created only to test the code. It is prominently labelled **non-official** and must never be used to validate a production filing. When the downloaded official package exists locally, the test suite also extracts the sample XML from AUSTRAC's included specification and confirms that the official schema accepts it.

Run verification:

```bash
python -m unittest discover -s tests -v
```

See [examples](examples/README.md) for a safe smoke test and [contributing](CONTRIBUTING.md) before submitting changes.

## Known limits

- The official package is publicly fetchable but not bundled. The locally imported package and its included sample document have been exercised successfully, but other clones must fetch or import their own copy.
- No IFTI, TTR or legacy SMR profiles exist.
- XSD imports work only when their local references resolve; there is no schema registry or signed schema manifest.
- GFS checks are deterministic pattern checks and can produce false positives or false negatives.
- Schema diff does not fully analyse imports, assertions, identity constraints, regular-expression facets or application-level rules.
- No AUSTRAC upload/API integration is implemented.
- No qualified AML professional or reporting-platform team has piloted this version.

See [architecture](docs/architecture.md) and [security](SECURITY.md). This project is not legal advice.

## Licence

MIT. Linked AUSTRAC material remains subject to its own terms.
