# Architecture

```text
XML report ──┐
             ├─ secure local parser ── profile checks ── XSD validation ── GFS lint ── text / JSON / SARIF
official XSD ┘

old XSD ──┐
          ├─ secure local parser ── structural inventory diff ── text / JSON
new XSD ──┘
```

The validation path is deterministic and has no network client. `lxml` performs the hardened first parse and supplies line-aware application checks. `xmlschema.XMLSchema11` compiles and evaluates the official XSD 1.1 assertions; local schema includes are sandboxed to the schema directory and instance `schemaLocation` hints are ignored. Application checks duplicate selected high-value constraints, such as `<reportCount>`, to produce stable rule identifiers and add checks the XSD cannot know, such as the actual basename matching `<fileName>`.

The separate `schema fetch` path is the only networked feature. It allows one pinned AUSTRAC HTTPS package URL, applies compressed and uncompressed size limits, rejects path traversal and symbolic links, and records SHA-256 provenance. Validation itself continues to run offline.

The schema diff inventories named elements, attributes and types, plus selected occurrence and enumeration constraints. It flags likely migration risks but is deliberately not described as a compatibility proof.

## Trust boundaries

The report and schema are untrusted inputs. DTD and entity declarations are rejected before parsing. The parser disables network access and entity resolution. XSD resolution is local-only and confined to the selected schema directory. Raw parser and XSD messages are not returned because they may contain source values; diagnostics are normalised to generic messages and structural positions. XSD diagnostics are capped at 25 per run.
