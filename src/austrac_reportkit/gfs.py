from __future__ import annotations

import re

from .models import Diagnostic, Severity, SourceReference


SMR_GUIDANCE = SourceReference(
    title="AUSTRAC: Suspicious matter reports",
    url=(
        "https://www.austrac.gov.au/industry-and-business/obligations-and-guidance/"
        "your-amlctf-program/reporting-us/suspicious-matter-reports"
    ),
    last_verified="2026-08-28",
)

RULE_IDS = (
    "GFS-EMPTY-001",
    "GFS-ALL-CAPS-001",
    "GFS-PLACEHOLDER-001",
    "GFS-TFN-001",
    "GFS-WALLET-001",
    "GFS-ACRONYM-001",
)

_PLACEHOLDER = re.compile(
    r"\b(?:N/?A|UNKNOWN|NOT PROVIDED|DUMMY DATA|TBC|TBD)\b", re.IGNORECASE
)
_TFN = re.compile(
    r"\b(?:TFN|tax\s+file\s+number)\s*[:#-]?\s*\d(?:[ -]?\d){7,8}\b",
    re.IGNORECASE,
)
_ETHEREUM = re.compile(r"\b0x[a-fA-F0-9]{40}\b")
_BITCOIN = re.compile(r"\b(?:bc1|[13])[a-zA-HJ-NP-Z0-9]{25,62}\b")
_ACRONYM = re.compile(r"\b[A-Z][A-Z0-9/&-]{1,7}\b")
_ALLOWED_ACRONYMS = {
    "AML", "CTF", "KYC", "SMR", "AUSTRAC", "GFS", "AUD", "USD", "EUR",
    "GBP", "ACT", "NSW", "NT", "QLD", "SA", "TAS", "VIC", "WA",
}


def _diagnostic(
    rule_id: str,
    severity: Severity,
    message: str,
    remediation: str,
    location: str,
    line: int | None,
) -> Diagnostic:
    return Diagnostic(
        rule_id=rule_id,
        severity=severity,
        message=message,
        remediation=remediation,
        location=location,
        line=line,
        source=SMR_GUIDANCE,
    )


def lint_gfs(text: str, location: str, line: int | None = None) -> list[Diagnostic]:
    """Lint one grounds-for-suspicion narrative without returning its content."""
    findings: list[Diagnostic] = []
    stripped = text.strip()
    if not stripped:
        findings.append(
            _diagnostic(
                "GFS-EMPTY-001",
                Severity.ERROR,
                "The grounds-for-suspicion narrative is empty.",
                "Add a factual summary of the suspicious activity and why the suspicion was formed.",
                location,
                line,
            )
        )
        return findings

    letters = [char for char in stripped if char.isalpha()]
    uppercase = [char for char in letters if char.isupper()]
    mostly_uppercase = len(letters) >= 40 and len(uppercase) / len(letters) > 0.60
    if mostly_uppercase:
        findings.append(
            _diagnostic(
                "GFS-ALL-CAPS-001",
                Severity.WARNING,
                "Most narrative text is uppercase.",
                "Use normal sentence case and reserve uppercase for recognised acronyms.",
                location,
                line,
            )
        )

    if _PLACEHOLDER.search(stripped):
        findings.append(
            _diagnostic(
                "GFS-PLACEHOLDER-001",
                Severity.WARNING,
                "The narrative contains a placeholder or dummy value.",
                "Replace known values; leave unknown optional form fields blank and track gaps outside the filing text.",
                location,
                line,
            )
        )

    if _TFN.search(stripped):
        findings.append(
            _diagnostic(
                "GFS-TFN-001",
                Severity.ERROR,
                "The narrative appears to contain a Tax File Number.",
                "Remove it and have an authorised reviewer confirm that no prohibited identifier remains.",
                location,
                line,
            )
        )

    if _ETHEREUM.search(stripped) or _BITCOIN.search(stripped):
        findings.append(
            _diagnostic(
                "GFS-WALLET-001",
                Severity.WARNING,
                "The narrative appears to contain a virtual-asset wallet address.",
                "Move the address to the designated structured field and retain only the relevant explanation here.",
                location,
                line,
            )
        )

    acronyms = {
        token
        for token in _ACRONYM.findall(stripped)
        if token not in _ALLOWED_ACRONYMS and not token.isdigit()
    }
    if acronyms and not mostly_uppercase:
        findings.append(
            _diagnostic(
                "GFS-ACRONYM-001",
                Severity.INFO,
                f"The narrative contains {len(acronyms)} possibly unexplained acronym(s) or internal term(s).",
                "Spell out internal systems and team names on first use; dismiss false positives during human review.",
                location,
                line,
            )
        )

    return findings
