#!/usr/bin/env python3
"""Reject legal graphs with ambiguous identities or table references."""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from regulation_catalog import load_regulations

ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "data" / "graph"
REGULATIONS = [(item["id"], item["graph_file"]) for item in load_regulations()]
LEGAL_TYPES = {"article", "chapter", "section", "paragraph", "subparagraph", "appendix", "table"}
SCOPED_TYPES = {"section", "paragraph", "table"}


def number(value: object) -> str:
    return re.sub(r"\s+", "", str(value or "").strip().lower()).rstrip(".)")


def legal_type(node: dict) -> str:
    # The viewer deliberately resolves a subparagraph as a paragraph too.
    return "paragraph" if node.get("type") == "subparagraph" else str(node.get("type") or "")


def scope(node: dict, by_id: dict[str, dict]) -> str:
    """Geef de juridische ouderstructuur voor herbruikbare nummeringen.

    Afdelingen, paragrafen en tabellen mogen in een andere afdeling, hoofdstuk
    of bijlage opnieuw bij 1 beginnen. Alleen dezelfde nummering binnen
    dezelfde juridische ouderstructuur is dubbelzinnig.
    """
    parts: list[str] = []
    parent_id = str(node.get("parent") or "").strip()
    seen: set[str] = set()
    while parent_id and parent_id not in seen:
        seen.add(parent_id)
        parent = by_id.get(parent_id)
        if not parent:
            break
        kind = legal_type(parent)
        no = number(parent.get("number_display") or parent.get("number"))
        if kind in LEGAL_TYPES and no:
            parts.append(f"{kind}:{no}")
        parent_id = str(parent.get("parent") or "").strip()
    return "/".join(reversed(parts))


def validate_graph(path: Path) -> list[str]:
    graph = json.loads(path.read_text(encoding="utf-8"))
    nodes = graph.get("nodes") or []
    problems: list[str] = []
    ids: dict[str, int] = {}
    by_id = {str(node.get("id") or "").strip(): node for node in nodes if str(node.get("id") or "").strip()}
    keys: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for position, node in enumerate(nodes):
        node_id = str(node.get("id") or "").strip()
        if not node_id:
            problems.append(f"node zonder interne id op positie {position}")
        elif node_id in ids:
            problems.append(f"dubbele interne id {node_id!r} op posities {ids[node_id]} en {position}")
        else:
            ids[node_id] = position
        kind = legal_type(node)
        no = number(node.get("number_display") or node.get("number"))
        if kind in LEGAL_TYPES and no:
            node_scope = scope(node, by_id) if kind in SCOPED_TYPES else ""
            keys[(kind, no, node_scope)].append(node)
    for (kind, no, node_scope), entries in sorted(keys.items()):
        if len(entries) > 1:
            labels = ", ".join(str(item.get("id") or "?") for item in entries)
            qualifier = f" binnen {node_scope}" if node_scope else ""
            problems.append(f"dubbele juridische sleutel {kind}:{no}{qualifier} ({labels})")
    for issue in graph.get("validation_issues") or []:
        if str(issue.get("kind") or "") == "ambiguous_table_reference":
            problems.append(
                f"dubbelzinnige tabelverwijzing {issue.get('source_article') or '?'} -> "
                f"{issue.get('target') or '?'} ({issue.get('reason') or 'onbekende oorzaak'})"
            )
    return problems


def main() -> int:
    failures: list[str] = []
    checked = 0
    for label, filename in REGULATIONS:
        path = GRAPH / filename
        if not path.exists():
            failures.append(f"{label}: graph ontbreekt")
            continue
        checked += 1
        failures.extend(f"{label}: {problem}" for problem in validate_graph(path))
    if failures:
        print("Identiteitscontrole van juridische grafen is mislukt:", file=sys.stderr)
        print(*[f"- {failure}" for failure in failures], sep="\n", file=sys.stderr)
        return 1
    print(f"Juridische identiteiten en tabelverwijzingen zijn eenduidig gecontroleerd in {checked} regelingen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
