from __future__ import annotations

import re
from pathlib import Path

from lxml import etree


DEFAULT_MAX_BYTES = 10 * 1024 * 1024
_FORBIDDEN_DECLARATION = re.compile(br"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)


class SafeXmlError(ValueError):
    def __init__(self, message: str, line: int | None = None, column: int | None = None):
        super().__init__(message)
        self.line = line
        self.column = column


def read_limited(path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> bytes:
    size = path.stat().st_size
    if size > max_bytes:
        raise SafeXmlError(f"File exceeds the configured {max_bytes}-byte limit.")
    return path.read_bytes()


def parse_xml_file(path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> etree._ElementTree:
    raw = read_limited(path, max_bytes)
    if _FORBIDDEN_DECLARATION.search(raw):
        raise SafeXmlError("DTD and entity declarations are not allowed.")
    try:
        raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SafeXmlError("Input must be UTF-8 encoded.") from exc

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        recover=False,
        huge_tree=False,
        remove_comments=False,
    )
    try:
        return etree.fromstring(raw, parser=parser).getroottree()
    except etree.XMLSyntaxError as exc:
        line, column = exc.position if exc.position else (None, None)
        raise SafeXmlError("XML is not well formed.", line, column) from exc
