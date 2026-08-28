# Official SMR v3.0 schema package

AUSTRAC's document library publicly lists **SMR v3.0 schema and SMR v3.0 specifications document** as a ZIP for bulk file uploads after 1 July 2026. Downloading that current package does not require an AUSTRAC Online account or an application.

Source page: <https://www.austrac.gov.au/industry-and-business/austrac-online/austrac-online-guides-and-resources/austrac-online-document-library>

Pinned package URL:

```text
https://www.austrac.gov.au/sites/default/files/2026-06/SMR%20v3.0%20schema%20and%20SMR%20v3.0%20specifications%20document.zip
```

Reviewed release pin recorded by ReportKit v0.4.0:

```text
archive bytes: 1403585
archive SHA-256: a28625164c29915473408351b3ffc02d79fe3f136c4ef80945a2e40acb77d668
SMR-3-0.xsd SHA-256: f78c9679777b02734d9ad47828effa31fbae3b6dc387ad98f600212b2ccc1e79
```

These values were calculated from the package downloaded on 28 August 2026. They are a project release pin, **not an AUSTRAC-published checksum**.

The repository records the corresponding official-sample test result in [`docs/evidence/smr-v3.0-verification.json`](evidence/smr-v3.0-verification.json). The evidence contains hashes and results only, not AUSTRAC's package or sample content.

Fetch it:

```powershell
austrac-reportkit schema fetch --destination vendor/austrac/smr-v3.0
```

Downloaded files are deliberately ignored by Git. The public page does not publish a checksum or state that third parties may redistribute the package. `provenance.json` records the bytes received over HTTPS and detects later local tampering; it does not substitute for a publisher-signed checksum. Fetch and import reject archives that do not match the release pin.

If the command cannot reach AUSTRAC, download the ZIP from the source page in a normal browser and do not obtain it from an unverified mirror. Then run:

```powershell
austrac-reportkit schema import path\to\official.zip --destination vendor/austrac/smr-v3.0
```

The import path performs the same extraction and local provenance checks. Because AUSTRAC publishes no checksum on the page, it still cannot independently prove publisher authenticity.

## When the pin fails

Do not immediately replace the expected hash. Download the package through the official document-library page, compare its contents and specification revision with the reviewed package, run `schema-diff`, rerun the official sample test and document the change in `CHANGELOG.md`. Only then update the pin and release a new ReportKit version.

## Automated-host availability

On 28 August 2026, the AUSTRAC package request timed out from both the local automation environment and a GitHub-hosted runner, while manual browser download remained available. For that reason, official-schema fetching is a manually triggered external integration probe and is not a required pull-request check. The supported fallback is browser download followed by `schema import`.
