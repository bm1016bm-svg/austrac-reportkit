from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lxml import etree

from .xmlio import DEFAULT_MAX_BYTES, parse_xml_file


XSD_NS = "http://www.w3.org/2001/XMLSchema"
DECLARATION_KINDS = {"element", "attribute", "complexType", "simpleType"}


def _local_name(node: etree._Element) -> str:
    return etree.QName(node).localname


def _semantic_id(node: etree._Element) -> str:
    parts: list[str] = []
    current: etree._Element | None = node
    while current is not None:
        kind = _local_name(current)
        name = current.get("name")
        ref = current.get("ref")
        if kind in DECLARATION_KINDS and (name or ref):
            parts.append(f"{kind}:{name or ref}")
        current = current.getparent()
    return "/".join(reversed(parts))


def _properties(node: etree._Element) -> dict[str, Any]:
    kind = _local_name(node)
    properties: dict[str, Any] = {}
    for key in ("type", "ref", "base", "use", "mixed", "abstract", "nillable"):
        if node.get(key) is not None:
            properties[key] = node.get(key)
    if kind == "element" and node.getparent() is not None:
        is_global = _local_name(node.getparent()) == "schema"
        if not is_global:
            properties["minOccurs"] = node.get("minOccurs", "1")
            properties["maxOccurs"] = node.get("maxOccurs", "1")
    restriction = node.find(f".//{{{XSD_NS}}}restriction")
    if restriction is not None and restriction.get("base"):
        properties["restrictionBase"] = restriction.get("base")
    enumerations = sorted(
        item.get("value")
        for item in node.findall(f".//{{{XSD_NS}}}enumeration")
        if item.get("value") is not None
    )
    if enumerations:
        properties["enumerations"] = enumerations
    return properties


def inventory_schema(path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> dict[str, Any]:
    tree = parse_xml_file(path, max_bytes)
    root = tree.getroot()
    declarations: dict[str, dict[str, Any]] = {}
    duplicates: set[str] = set()
    for node in root.xpath(
        ".//xsd:element[@name or @ref] | .//xsd:attribute[@name or @ref] | "
        ".//xsd:complexType[@name] | .//xsd:simpleType[@name]",
        namespaces={"xsd": XSD_NS},
    ):
        semantic_id = _semantic_id(node)
        if semantic_id in declarations:
            duplicates.add(semantic_id)
            continue
        declarations[semantic_id] = {
            "kind": _local_name(node),
            "properties": _properties(node),
        }
    return {
        "document": path.name,
        "target_namespace": root.get("targetNamespace"),
        "declarations": declarations,
        "ambiguous_declarations": sorted(duplicates),
    }


def _max_as_number(value: str) -> float:
    return float("inf") if value == "unbounded" else float(value)


def _classify_change(kind: str, before: dict[str, Any], after: dict[str, Any]) -> str:
    if kind == "removed":
        return "potentially_breaking"
    if kind == "added":
        min_occurs = after.get("minOccurs")
        if min_occurs is not None and int(min_occurs) > 0:
            return "potentially_breaking"
        return "review"

    if before.get("type") != after.get("type"):
        return "potentially_breaking"
    if before.get("restrictionBase") != after.get("restrictionBase"):
        return "potentially_breaking"
    if "minOccurs" in before and int(after.get("minOccurs", "1")) > int(before["minOccurs"]):
        return "potentially_breaking"
    if "maxOccurs" in before and _max_as_number(after.get("maxOccurs", "1")) < _max_as_number(before["maxOccurs"]):
        return "potentially_breaking"
    removed_enums = set(before.get("enumerations", [])) - set(after.get("enumerations", []))
    if removed_enums:
        return "potentially_breaking"
    return "review"


def compare_schemas(old_path: Path, new_path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> dict[str, Any]:
    old = inventory_schema(old_path, max_bytes)
    new = inventory_schema(new_path, max_bytes)
    old_items = old["declarations"]
    new_items = new["declarations"]
    changes: list[dict[str, Any]] = []

    for declaration_id in sorted(set(old_items) | set(new_items)):
        before = old_items.get(declaration_id)
        after = new_items.get(declaration_id)
        if before is None:
            kind = "added"
        elif after is None:
            kind = "removed"
        elif before == after:
            continue
        else:
            kind = "changed"
        changes.append(
            {
                "declaration": declaration_id,
                "change": kind,
                "risk": _classify_change(
                    kind,
                    (before or {}).get("properties", {}),
                    (after or {}).get("properties", {}),
                ),
                "before": before,
                "after": after,
            }
        )

    namespace_changed = old["target_namespace"] != new["target_namespace"]
    if namespace_changed:
        changes.insert(
            0,
            {
                "declaration": "schema/@targetNamespace",
                "change": "changed",
                "risk": "potentially_breaking",
                "before": old["target_namespace"],
                "after": new["target_namespace"],
            },
        )
    return {
        "result_schema_version": "1.0",
        "analysis": "structural_inventory_diff",
        "old_schema": old["document"],
        "new_schema": new["document"],
        "namespace_changed": namespace_changed,
        "summary": {
            "changes": len(changes),
            "potentially_breaking": sum(item["risk"] == "potentially_breaking" for item in changes),
            "review": sum(item["risk"] == "review" for item in changes),
        },
        "limitations": (
            "This is a structural inventory diff, not a proof of backward compatibility. "
            "Imported schemas, assertions, identity constraints, regex facets and application-level validation require review."
        ),
        "ambiguous_declarations": sorted(
            set(old["ambiguous_declarations"]) | set(new["ambiguous_declarations"])
        ),
        "changes": changes,
    }


def render_schema_diff(payload: dict[str, Any], output_format: str) -> str:
    if output_format == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    summary = payload["summary"]
    lines = [
        "AUSTRAC ReportKit schema diff",
        f"Old: {payload['old_schema']}",
        f"New: {payload['new_schema']}",
        f"Changes: {summary['changes']} ({summary['potentially_breaking']} potentially breaking)",
        "",
    ]
    for item in payload["changes"]:
        lines.append(
            f"[{item['risk'].upper()}] {item['change']} {item['declaration']}"
        )
    lines.extend(["", payload["limitations"]])
    return "\n".join(lines) + "\n"
