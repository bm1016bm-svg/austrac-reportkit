from __future__ import annotations

from pathlib import Path

from lxml import etree
import xmlschema

from .gfs import RULE_IDS as GFS_RULE_IDS
from .gfs import lint_gfs
from .models import Diagnostic, Severity, ValidationResult
from .profiles import get_profile
from .xmlio import DEFAULT_MAX_BYTES, SafeXmlError, parse_xml_file


CORE_RULE_IDS = (
    "XML-SECURITY-001",
    "XML-PARSE-001",
    "XML-PROFILE-001",
    "XML-FILENAME-001",
    "XML-REPORT-COUNT-001",
    "XSD-COMPILE-001",
    "XSD-PROFILE-001",
    "XSD-VALIDATION-001",
)
MAX_SCHEMA_DIAGNOSTICS = 25


def _diagnostic(
    rule_id: str,
    severity: Severity,
    message: str,
    remediation: str,
    location: str = "document",
    line: int | None = None,
    column: int | None = None,
) -> Diagnostic:
    return Diagnostic(
        rule_id=rule_id,
        severity=severity,
        message=message,
        remediation=remediation,
        location=location,
        line=line,
        column=column,
    )


def _safe_parse(path: Path, max_bytes: int, kind: str) -> tuple[etree._ElementTree | None, Diagnostic | None]:
    try:
        return parse_xml_file(path, max_bytes), None
    except SafeXmlError as exc:
        security_failure = "DTD" in str(exc) or "entity" in str(exc)
        return None, _diagnostic(
            "XML-SECURITY-001" if security_failure else "XML-PARSE-001",
            Severity.ERROR,
            f"{kind} was rejected: {exc}",
            "Use a well-formed UTF-8 file without DTD/entity declarations and within the configured size limit.",
            kind.lower(),
            exc.line,
            exc.column,
        )
    except OSError:
        return None, _diagnostic(
            "XML-PARSE-001",
            Severity.ERROR,
            f"{kind} could not be read.",
            "Check that the path exists and is readable.",
            kind.lower(),
        )


def validate_report(
    report_path: Path,
    schema_path: Path,
    *,
    profile_id: str = "smr-3.0",
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> ValidationResult:
    profile = get_profile(profile_id)
    result = ValidationResult(
        document=report_path.name,
        schema_document=schema_path.name,
        profile=profile.profile_id,
        checked_rules=list(CORE_RULE_IDS + GFS_RULE_IDS),
    )

    schema_tree, schema_problem = _safe_parse(schema_path, max_bytes, "XSD schema")
    if schema_problem:
        result.diagnostics.append(schema_problem)
        return result

    assert schema_tree is not None
    schema_root = schema_tree.getroot()
    schema_namespace = schema_root.get("targetNamespace")
    if schema_namespace != profile.namespace:
        result.diagnostics.append(
            _diagnostic(
                "XSD-PROFILE-001",
                Severity.ERROR,
                "The supplied XSD target namespace does not match the selected report profile.",
                "Select the matching profile or supply the correct official XSD.",
                "xsd/@targetNamespace",
                schema_root.sourceline,
            )
        )
    try:
        resolved_schema = schema_path.resolve()
        schema = xmlschema.XMLSchema11(
            resolved_schema,
            allow="sandbox",
            base_url=resolved_schema.parent.as_uri(),
            defuse="always",
        )
    except (OSError, xmlschema.XMLSchemaException):
        result.diagnostics.append(
            _diagnostic(
                "XSD-COMPILE-001",
                Severity.ERROR,
                "The supplied XSD could not be compiled as XML Schema 1.1.",
                "Confirm that the complete official schema set and all local includes are available in the schema directory.",
                "xsd",
            )
        )
        return result

    report_tree, report_problem = _safe_parse(report_path, max_bytes, "XML report")
    if report_problem:
        result.diagnostics.append(report_problem)
        return result
    assert report_tree is not None

    root = report_tree.getroot()
    root_qname = etree.QName(root)
    result.namespace = root_qname.namespace
    if root_qname.localname != profile.root_element or root_qname.namespace != profile.namespace:
        result.diagnostics.append(
            _diagnostic(
                "XML-PROFILE-001",
                Severity.ERROR,
                "The XML root element or namespace does not match the selected report profile.",
                "Generate the report with the selected profile's root element and namespace.",
                "/*",
                root.sourceline,
            )
        )

    ns = {"smr": profile.namespace}
    filename_node = root.find("smr:fileName", ns)
    if filename_node is not None and (filename_node.text or "").strip() != report_path.name:
        result.diagnostics.append(
            _diagnostic(
                "XML-FILENAME-001",
                Severity.ERROR,
                "The fileName element does not match the XML file's actual basename.",
                "Set fileName to the exact submitted XML filename.",
                "/smr:smrList/smr:fileName",
                filename_node.sourceline,
            )
        )

    count_node = root.find("smr:reportCount", ns)
    reports = root.findall("smr:smr", ns)
    if count_node is not None:
        try:
            declared_count = int((count_node.text or "").strip())
        except ValueError:
            declared_count = -1
        if declared_count != len(reports):
            result.diagnostics.append(
                _diagnostic(
                    "XML-REPORT-COUNT-001",
                    Severity.ERROR,
                    f"reportCount is inconsistent with the number of smr elements ({len(reports)} found).",
                    "Set reportCount to the exact number of smr elements in this file.",
                    "/smr:smrList/smr:reportCount",
                    count_node.sourceline,
                )
            )

    schema_errors = schema.iter_errors(report_tree, use_location_hints=False)
    reported_schema_errors = 0
    suppressed_schema_errors = False
    for error in schema_errors:
        result.schema_valid = False
        if reported_schema_errors >= MAX_SCHEMA_DIAGNOSTICS:
            suppressed_schema_errors = True
            break
        error_element = getattr(error, "elem", None)
        error_line = getattr(error_element, "sourceline", None)
        result.diagnostics.append(
            _diagnostic(
                "XSD-VALIDATION-001",
                Severity.ERROR,
                "The XML document does not satisfy the supplied XSD 1.1 schema.",
                "Use the line to correct the structure or value without logging report content.",
                "document",
                error_line,
            )
        )
        reported_schema_errors += 1

    if result.schema_valid is None:
        result.schema_valid = True
    if suppressed_schema_errors:
        result.diagnostics.append(
            _diagnostic(
                "XSD-VALIDATION-001",
                Severity.INFO,
                "Additional XSD errors were suppressed after the diagnostic limit was reached.",
                "Fix the reported errors and run validation again.",
            )
        )

    gfs_nodes = root.xpath("//*[local-name()='groundsForSuspicion']")
    for index, node in enumerate(gfs_nodes, start=1):
        narrative = "".join(node.itertext())
        result.diagnostics.extend(
            lint_gfs(
                narrative,
                f"groundsForSuspicion[{index}]",
                node.sourceline,
            )
        )

    result.diagnostics.sort(
        key=lambda item: (-int(item.severity), item.line or 0, item.rule_id)
    )
    return result
