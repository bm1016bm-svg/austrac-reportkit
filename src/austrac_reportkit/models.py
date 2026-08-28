from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import IntEnum
from typing import Any


class Severity(IntEnum):
    INFO = 1
    WARNING = 2
    ERROR = 3

    @classmethod
    def from_name(cls, value: str) -> "Severity":
        try:
            return cls[value.strip().upper()]
        except KeyError as exc:
            raise ValueError("Severity must be one of: info, warning, error") from exc


@dataclass(frozen=True)
class SourceReference:
    title: str
    url: str
    last_verified: str


@dataclass(frozen=True)
class Diagnostic:
    rule_id: str
    severity: Severity
    message: str
    remediation: str
    location: str
    line: int | None = None
    column: int | None = None
    source: SourceReference | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["severity"] = self.severity.name.lower()
        return payload


@dataclass
class ValidationResult:
    document: str
    profile: str
    namespace: str | None = None
    schema_document: str | None = None
    schema_valid: bool | None = None
    diagnostics: list[Diagnostic] = field(default_factory=list)
    checked_rules: list[str] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return sum(item.severity == Severity.ERROR for item in self.diagnostics)

    @property
    def warnings(self) -> int:
        return sum(item.severity == Severity.WARNING for item in self.diagnostics)

    @property
    def infos(self) -> int:
        return sum(item.severity == Severity.INFO for item in self.diagnostics)

    @property
    def status(self) -> str:
        if self.errors:
            return "blocked"
        if self.warnings:
            return "human_review_required"
        return "preupload_checks_passed"

    def to_dict(self) -> dict[str, Any]:
        return {
            "result_schema_version": "1.0",
            "tool": {"name": "AUSTRAC ReportKit", "version": "0.4.0"},
            "document": self.document,
            "profile": self.profile,
            "namespace": self.namespace,
            "schema_document": self.schema_document,
            "schema_valid": self.schema_valid,
            "status": self.status,
            "disclaimer": (
                "Pre-upload engineering checks only. This result is not an AUSTRAC "
                "acceptance decision, legal advice, or a compliance certification."
            ),
            "summary": {
                "errors": self.errors,
                "warnings": self.warnings,
                "info": self.infos,
                "checked_rules": len(set(self.checked_rules)),
            },
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }
