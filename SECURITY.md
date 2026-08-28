# Security

AUSTRAC ReportKit is intended to process sensitive regulatory-report XML locally. Do not attach real reports to public issues, test fixtures or CI logs.

## Reporting a vulnerability

Open a private security advisory in the repository that hosts your deployment. Do not include customer data, production XML or credentials. A minimal synthetic reproducer is preferred.

## Current security boundary

- XML and XSD parsing disables DTD loading, external entities and network access.
- XSD 1.1 compilation confines local includes to the selected schema directory and ignores instance schema-location hints.
- Inputs have a configurable byte limit; the default is 10 MiB.
- diagnostics include rule identifiers, structural locations and line/column positions, but not element values.
- file processing is local and synchronous; there is no server, telemetry, persistence or external API.
- `schema fetch` is the only networked command. It downloads from one pinned AUSTRAC HTTPS URL, safely extracts into an empty destination and records local integrity hashes.

These controls reduce risk but do not make an untrusted workstation or CI runner safe. Use a controlled execution environment and your organisation's data-handling policy.
