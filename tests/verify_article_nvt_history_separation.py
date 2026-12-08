#!/usr/bin/env python3
"""Regressiecontrole: juridische artikelhistorie en NvT-fragmenten blijven gescheiden.

Deze eerste proef bestrijkt alle actuele artikelen van BAL § 4.119. Dezelfde
functies werken catalogus- en boomgestuurd en zijn daardoor herbruikbaar voor
elke regeling en paragraaf.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from article_history_common import article_numbers_in_paragraph
from regulation_catalog import load_regulations


def source_id(url: str) -> str:
    path = urlsplit(url).path.lower()
    match = re.search(r"/(?:stb|stcrt)-\d{4}-\d+(?:-[^/.]+)?\.html$", path)
    return match.group(0).removesuffix(".html").lstrip("/") if match else ""


catalog = load_regulations()
catalog_sources = {
    source_id(str(document.get("url", "")))
    for regulation in catalog
    for document in regulation.get("documents", [])
    if source_id(str(document.get("url", "")))
}
graph = json.loads((ROOT / "data" / "graph" / "bal_legal_graph.json").read_text(encoding="utf-8"))
article_numbers = article_numbers_in_paragraph(graph, "4.119")
all_bal_articles = {
    str(node.get("number_display", node.get("number", ""))).strip().lower()
    for node in graph.get("nodes", [])
    if str(node.get("type", "")).lower() == "article"
}
notes = json.loads((ROOT / "data" / "article_notes.json").read_text(encoding="utf-8"))["regulations"]["BAL"]

assert article_numbers == {
    "4.1219", "4.1220", "4.1221", "4.1222", "4.1222a", "4.1223", "4.1224",
    "4.1225", "4.1226", "4.1227", "4.1228", "4.1229", "4.1230",
}, "BAL § 4.119 bevat onverwachte actuele artikelen; actualiseer de proef bewust."
assert article_numbers <= set(notes), "Voor een actueel artikel ontbreekt de NvT-indexregel."

fragments = []
for article in sorted(article_numbers):
    entry = notes[article]
    assert entry.get("paragraph") == "§ 4.119", f"{article}: verkeerde NvT-paragraaf."
    for note in entry.get("notes", []):
        identifier = source_id(str(note.get("url", "")))
        assert identifier in catalog_sources, f"{article}: NvT-bron is niet centraal geregistreerd: {note.get('url')}"
        assert note.get("source_headings"), f"{article}: NvT-fragment heeft geen officiële kop."
        assert note.get("text"), f"{article}: NvT-fragment heeft geen tekst."
        # Een wijzigingsnota kan terecht ook een artikel uit een voormalige of
        # aangrenzende paragraaf toelichten. De juridische regelinggrens is de
        # harde grens; een tijdelijke paragraafgrens zou hier een vals alarm geven.
        assert {str(item).lower() for item in note.get("shared_for", [])} <= all_bal_articles, (
            f"{article}: gedeeld NvT-fragment wijst naar een onbekend BAL-artikel."
        )
        fragments.append((article, identifier, tuple(note.get("source_headings", []))))

source_moments = {identifier for _, identifier, _ in fragments}
assert len(fragments) > len(source_moments), "De proef moet aantonen dat meerdere NvT-fragmenten één bronmoment kunnen vormen."
history_builder = (ROOT / "tools" / "verify_article_history_snapshots.py").read_text(encoding="utf-8")
assert "article_notes" not in history_builder, "Artikelhistorie mag haar wijzigingsteller niet uit NvT-fragmenten afleiden."
assert "/regeling-versies?" in history_builder and "regulation_snapshot" in history_builder, (
    "Artikelhistorie moet officiële regelingversies en officiële artikelteksten vergelijken."
)

print(
    f"BAL § 4.119 gecontroleerd: {len(article_numbers)} actuele artikelen, "
    f"{len(fragments)} NvT-fragmenten uit {len(source_moments)} officiële bronmomenten."
)
