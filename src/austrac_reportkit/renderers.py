from __future__ import annotations

import json
from typing import Any

from .models import Severity, ValidationResult


def render_text(result: ValidationResult) -> str:
    lines = [
        "AUSTRAC ReportKit",
        f"Document: {result.document}",
        f"Profile: {result.profile}",
        f"Schema: {result.schema_document or '-'}",
        f"Status: {result.status}",
        f"Summary: {result.errors} error(s), {result.warnings} warning(s), {result.infos} info",
        "",
    ]
    if not result.diagnostics:
        lines.append("No issues were found by the configured pre-upload checks.")
    for item in result.diagnostics:
        position = item.location
        if item.line is not None:
            position += f":{item.line}"
            if item.column is not None:
                position += f":{item.column}"
        lines.extend(
            [
                f"[{item.severity.name}] {item.rule_id} at {position}",
                f"  {item.message}",
                f"  Fix: {item.remediation}",
            ]
        )
    lines.extend(["", "Pre-upload checks only; not an AUSTRAC acceptance or compliance decision."])
    return "\n".join(lines) + "\n"


def render_json(result: ValidationResult) -> str:
    return json.dumps(result.to_dict(), indent=2, ensure_ascii=False) + "\n"


def _sarif_level(severity: Severity) -> str:
    return {Severity.ERROR: "error", Severity.WARNING: "warning", Severity.INFO: "note"}[severity]


def render_sarif(result: ValidationResult) -> str:
    rules: dict[str, dict[str, Any]] = {}
    sarif_results: list[dict[str, Any]] = []
    for item in result.diagnostics:
        rules.setdefault(
            item.rule_id,
            {
                "id": item.rule_id,
                "shortDescription": {"text": item.message},
                "help": {"text": item.remediation},
            },
        )
        region: dict[str, int] = {}
        if item.line is not None:
            region["startLine"] = max(1, item.line)
        if item.column is not None:
            region["startColumn"] = max(1, item.column)
        physical: dict[str, Any] = {"artifactLocation": {"uri": result.document}}
        if region:
            physical["region"] = region
        sarif_results.append(
            {
                "ruleId": item.rule_id,
                "level": _sarif_level(item.severity),
                "message": {"text": item.message},
                "locations": [{"physicalLocation": physical}],
            }
        )

    payload = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "AUSTRAC ReportKit",
                        "version": "0.4.0",
                        "informationUri": "https://github.com/bm1016bm-svg/austrac-reportkit",
                        "rules": list(rules.values()),
                    }
                },
                "results": sarif_results,
            }
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def render_result(result: ValidationResult, output_format: str) -> str:
    if output_format == "text":
        return render_text(result)
    if output_format == "json":
        return render_json(result)
    if output_format == "sarif":
        return render_sarif(result)
    raise ValueError(f"Unknown output format: {output_format}")
