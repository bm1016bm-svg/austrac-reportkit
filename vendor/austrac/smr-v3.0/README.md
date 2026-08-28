# AUSTRAC SMR v3.0 package cache

Run from the repository root:

```powershell
austrac-reportkit schema fetch --destination vendor/austrac/smr-v3.0
```

The command downloads only from the pinned AUSTRAC document-library URL, extracts the package with path and size checks, records SHA-256 hashes in `provenance.json`, and locates `SMR-3-0.xsd`.

ReportKit v0.4.0 expects archive SHA-256 `a28625164c29915473408351b3ffc02d79fe3f136c4ef80945a2e40acb77d668`. This is a reviewed project pin, not a checksum published by AUSTRAC.

The published SMR v3.0 schema is XSD 1.1 and contains `xs:assert` rules. AUSTRAC ReportKit v0.4 validates it with an XSD 1.1-capable engine; XSD 1.0-only tooling will reject or incompletely process this schema.

Downloaded files are ignored by Git. AUSTRAC publishes the package publicly, but this project does not assume redistribution rights. See the [official document library](https://www.austrac.gov.au/industry-and-business/austrac-online/austrac-online-guides-and-resources/austrac-online-document-library).

For a browser-downloaded official ZIP:

```powershell
austrac-reportkit schema import path\to\official.zip --destination vendor/austrac/smr-v3.0
```
