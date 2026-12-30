#!/usr/bin/env python3
"""Neutrale hulpfuncties voor gecontroleerde artikelhistorie.

Deze module leest alleen de actuele juridische boom. Hij bevat bewust geen
bronparser en leidt geen artikelwijzigingen af uit NvT-fragmenten.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET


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


def not_yet_in_force_articles(source_xml: Path) -> dict[str, dict[str, str]]:
    """Lees uitsluitend officieel aangekondigde, nog niet geldende artikelen.

    De juridische bron kan zulke artikelen al in de XML bevatten terwijl
    Wetten.nl voor de actuele versie nog geen artikelblok publiceert. Ze zijn
    daarom geen ontbrekende historie en mogen niet als actuele, gecontroleerde
    tekst worden gepresenteerd.
    """
    root = ET.parse(source_xml).getroot()
    found: dict[str, dict[str, str]] = {}
    for element in root.iter():
        if not element.tag.endswith("artikel") or element.attrib.get("status") != "nogniet":
            continue
        label = clean(element.attrib.get("label", ""))
        match = re.fullmatch(r"Artikel\s+([0-9][0-9a-z]*(?:\.[0-9a-z]+)*\*?)", label, re.I)
        if not match:
            continue
        number = match.group(1).lower()
        found[number] = {
            "article": number,
            "official_publication": clean(element.attrib.get("bron", "")),
            "publication_date": clean(element.attrib.get("publicatie_bron", "")),
            "effective_date": clean(element.attrib.get("inwerking", "")),
            "source_route": clean(element.attrib.get("bwb-ng-variabel-deel", "")).lstrip("/"),
        }
    return found


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default
