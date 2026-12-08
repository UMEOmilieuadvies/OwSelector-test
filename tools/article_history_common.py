#!/usr/bin/env python3
"""Neutrale hulpfuncties voor gecontroleerde artikelhistorie.

Deze module leest alleen de actuele juridische boom. Hij bevat bewust geen
bronparser en leidt geen artikelwijzigingen af uit NvT-fragmenten.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def article_numbers_in_paragraph(graph: dict, paragraph: str) -> set[str]:
    """Geef de actuele artikelen onder één juridische paragraaf terug."""
    wanted = clean(paragraph).removeprefix("§").strip().lower()
    nodes = {str(node.get("id")): node for node in graph.get("nodes", [])}
    roots = [
        node_id for node_id, node in nodes.items()
        if str(node.get("type", "")).lower() == "paragraph"
        and clean(str(node.get("number_display", node.get("number", "")))).removeprefix("§").strip().lower() == wanted
    ]
    if len(roots) != 1:
        raise RuntimeError(f"Paragraaf {paragraph} is niet eenduidig aangetroffen.")

    found: set[str] = set()

    def visit(node_id: str) -> None:
        node = nodes.get(node_id, {})
        if str(node.get("type", "")).lower() == "article":
            number = clean(str(node.get("number_display", node.get("number", "")))).lower()
            if number:
                found.add(number)
        for child in node.get("children", []):
            visit(str(child))

    visit(roots[0])
    return found


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default
