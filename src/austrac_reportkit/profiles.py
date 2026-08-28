from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ReportProfile:
    profile_id: str
    status: str
    report_type: str
    namespace: str
    root_element: str
    schema_filename: str
    schema_version: str
    effective_date: str
    specification_url: str
    package_url: str
    package_sha256: str
    package_bytes: int
    specification_revision: str
    schema_availability: str
    last_verified: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


OFFICIAL_DOCUMENT_LIBRARY = (
    "https://www.austrac.gov.au/industry-and-business/austrac-online/"
    "austrac-online-guides-and-resources/austrac-online-document-library"
)
OFFICIAL_SMR_3_PACKAGE = (
    "https://www.austrac.gov.au/sites/default/files/2026-06/"
    "SMR%20v3.0%20schema%20and%20SMR%20v3.0%20specifications%20document.zip"
)
OFFICIAL_SMR_3_ARCHIVE_SHA256 = (
    "a28625164c29915473408351b3ffc02d79fe3f136c4ef80945a2e40acb77d668"
)
OFFICIAL_SMR_3_ARCHIVE_BYTES = 1_403_585

SMR_3 = ReportProfile(
    profile_id="smr-3.0",
    status="published",
    report_type="Suspicious matter report",
    namespace="http://austrac.gov.au/schema/reporting/SMR-3-0",
    root_element="smrList",
    schema_filename="SMR-3-0.xsd",
    schema_version="3.0",
    effective_date="2026-07-01",
    specification_url=OFFICIAL_DOCUMENT_LIBRARY,
    package_url=OFFICIAL_SMR_3_PACKAGE,
    package_sha256=OFFICIAL_SMR_3_ARCHIVE_SHA256,
    package_bytes=OFFICIAL_SMR_3_ARCHIVE_BYTES,
    specification_revision="Published package listed 30 June 2026",
    schema_availability="Public download from the AUSTRAC Online document library",
    last_verified="2026-08-28",
)

SMR_3_DRAFT = ReportProfile(
    profile_id="smr-3.0-draft",
    status="draft",
    report_type="Suspicious matter report",
    namespace="http://austrac.gov.au/schema/reporting/SMR-3-0",
    root_element="smrList",
    schema_filename="SMR-3-0.xsd",
    schema_version="3.0 DRAFT",
    effective_date="2026-07-01",
    specification_url=(
        "https://www.austrac.gov.au/sites/default/files/2026-05/"
        "Draft%20Suspicious%20matter%20report%20-%20XML%20Schema%20"
        "specification%20document%20-%20May%202026.pdf"
    ),
    package_url=OFFICIAL_SMR_3_PACKAGE,
    package_sha256=OFFICIAL_SMR_3_ARCHIVE_SHA256,
    package_bytes=OFFICIAL_SMR_3_ARCHIVE_BYTES,
    specification_revision="1.0 (April 2026)",
    schema_availability="AUSTRAC Online; public specification says details are to be advised",
    last_verified="2026-08-28",
)

PROFILES = {SMR_3.profile_id: SMR_3, SMR_3_DRAFT.profile_id: SMR_3_DRAFT}


def get_profile(profile_id: str) -> ReportProfile:
    try:
        return PROFILES[profile_id]
    except KeyError as exc:
        raise ValueError(
            f"Unknown profile {profile_id!r}; available: {', '.join(sorted(PROFILES))}"
        ) from exc
