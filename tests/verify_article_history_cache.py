#!/usr/bin/env python3
"""Valideer een volledige, eerder geverifieerde artikelhistorie zonder netwerk.

Deze controle is uitsluitend bedoeld als tijdelijke fallback wanneer de
officiële bron tijdens een build onbereikbaar is. Oude, lege of uit NvT
afgeleide records worden uitdrukkelijk afgekeurd.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from article_history_common import article_numbers_in_paragraph, load_json
from regulation_catalog import load_regulations

DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")


def errors_for(history: dict, regulation: str, articles: set[str], expected: set[str]) -> list[str]:
    errors: list[str] = []
    if history.get("schema_version") != 2:
        return ["schema_version 2 ontbreekt"]
    records = history.get("articles")
    if not isinstance(records, dict):
        return ["artikelenverzameling ontbreekt"]
    for article in sorted(articles):
        key = f"{regulation}:{article}"
        record = records.get(key)
        if not isinstance(record, dict):
            errors.append(f"{key}: record ontbreekt")
            continue
        if record.get("verification") != "official_text_comparison":
            errors.append(f"{key}: verificatiemethode ontbreekt")
        if record.get("regulation") != regulation or record.get("article") != article:
            errors.append(f"{key}: juridische identiteit wijkt af")
        entries = record.get("entries")
        if not isinstance(entries, list) or record.get("modification_count") != len(entries):
            errors.append(f"{key}: teller en bronmomenten lopen uiteen")
            continue
        for entry in entries:
            if not isinstance(entry, dict) or not all(DATE.fullmatch(str(entry.get(field, ""))) for field in ("effective_date", "from_version", "to_version")):
                errors.append(f"{key}: onvolledig officieel vergelijkingsmoment")
                break
            if entry.get("source") != "Wetten.nl — officiële tekstvergelijking" or not str(entry.get("source_url", "")).startswith("https://wetten.overheid.nl/"):
                errors.append(f"{key}: officiële vergelijkingsbron ontbreekt")
                break
        if article in expected and not entries:
            errors.append(f"{key}: verwachte inhoudelijke wijziging ontbreekt")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", type=Path, required=True)
    parser.add_argument("--regulation", required=True)
    parser.add_argument("--paragraph", required=True)
    parser.add_argument("--expect-change", action="append", default=[])
    args = parser.parse_args()
    regulations = {item["id"]: item for item in load_regulations()}
    regulation = regulations.get(args.regulation.upper())
    if not regulation:
        parser.error(f"Onbekende regeling: {args.regulation}")
    graph = load_json(ROOT / "data" / "graph" / regulation["graph_file"], {})
    articles = article_numbers_in_paragraph(graph, args.paragraph)
    expected = {str(article).lower() for article in args.expect_change}
    errors = errors_for(load_json(args.history, {}), regulation["id"], articles, expected)
    if errors:
        raise RuntimeError("; ".join(errors))
    print(f"Geverifieerde fallback-historie gecontroleerd: {regulation['id']} § {args.paragraph}, {len(articles)} artikelen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
