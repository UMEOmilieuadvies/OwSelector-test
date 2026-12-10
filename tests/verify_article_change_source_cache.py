#!/usr/bin/env python3
"""Valideer zonder netwerk de lokale officiële bronlaag bij artikelhistorie."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
history = json.loads((ROOT / "data" / "article_history.json").read_text(encoding="utf-8"))
sources = json.loads((ROOT / "data" / "article_change_sources.json").read_text(encoding="utf-8"))
assert sources.get("schema_version") == 1, "Officiële artikelbronlaag ontbreekt."
articles = sources.get("articles", {})
coverage = sources.get("coverage", {})
for key, record in history.get("articles", {}).items():
    if record.get("verification") != "official_text_comparison":
        continue
    source = articles.get(key)
    assert isinstance(source, dict) and source.get("verification") == "official_article_change_overview", f"{key}: exacte officiële artikelwijzigingstabel ontbreekt."
    assert source.get("entries"), f"{key}: officiële artikelwijzigingstabel is leeg."
for regulation, report in coverage.items():
    assert report.get("complete") is True, f"{regulation}: bronlaag is niet volledig."
    assert isinstance(report.get("publication_digest"), str) and len(report["publication_digest"]) == 64, f"{regulation}: publicatievingerafdruk ontbreekt."
print("Lokale artikelbronlaag bevat voor ieder actueel artikel een exacte officiële wijzigingstabel.")
