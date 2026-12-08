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

from article_history_common import article_numbers_in_paragraph, load_json, not_yet_in_force_articles
from regulation_catalog import load_regulations

DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")


def errors_for(history: dict, regulation: str, articles: set[str], expected: set[str]) -> list[str]:
    errors: list[str] = []
    if history.get("schema_version") not in {2, 3}:
        return ["schema_version 2 of 3 ontbreekt"]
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
            if not isinstance(entry, dict) or not all(DATE.fullmatch(str(entry.get(field, ""))) for field in ("from_version", "to_version")) or (str(entry.get("effective_date", "")) and not DATE.fullmatch(str(entry.get("effective_date", "")))):
                errors.append(f"{key}: onvolledig officieel vergelijkingsmoment")
                break
            if entry.get("source") != "Wetten.nl — officiële tekstvergelijking" or not str(entry.get("source_url", "")).startswith("https://wetten.overheid.nl/"):
                errors.append(f"{key}: officiële vergelijkingsbron ontbreekt")
                break
        if article in expected and not entries:
            errors.append(f"{key}: verwachte inhoudelijke wijziging ontbreekt")
    return errors


def complete_history_errors(history: dict) -> list[str]:
    """Valideer zonder netwerk de complete, officieel geverifieerde basisset."""
    if history.get("schema_version") != 3:
        return ["schema_version 3 voor de volledige basis ontbreekt"]
    coverage = history.get("coverage")
    states = history.get("current_snapshots")
    if not isinstance(coverage, dict) or not isinstance(states, dict):
        return ["dekking of actuele snapshots ontbreekt"]

    errors: list[str] = []
    for regulation in load_regulations():
        reg_id = regulation["id"]
        report = coverage.get(reg_id, {})
        state = states.get(reg_id, {})
        if not isinstance(report, dict) or report.get("complete") is not True:
            errors.append(f"{reg_id}: volledige dekking ontbreekt")
            continue
        if not isinstance(state, dict) or not isinstance(state.get("articles"), dict):
            errors.append(f"{reg_id}: actuele snapshot ontbreekt")
            continue
        graph = load_json(ROOT / "data" / "graph" / regulation["graph_file"], {})
        graph_articles = {
            str(node.get("number_display", node.get("number", ""))).strip().lower()
            for node in graph.get("nodes", [])
            if str(node.get("type", "")).lower() == "article"
        }
        snapshot_articles = {
            str(item.get("number", "")).lower()
            for item in state["articles"].values()
            if isinstance(item, dict)
        }
        pending = report.get("pending_articles", {})
        if not isinstance(pending, dict):
            errors.append(f"{reg_id}: overzicht van aangekondigde artikelen ontbreekt")
            continue
        expected_pending = {
            number: metadata
            for number, metadata in not_yet_in_force_articles(ROOT / "data" / "source" / regulation["source_xml"]).items()
            if number not in snapshot_articles
        }
        if pending != expected_pending:
            errors.append(f"{reg_id}: aangekondigde artikelen zijn niet controleerbaar vastgelegd")
            continue
        active_articles = graph_articles - set(pending)
        if snapshot_articles != active_articles:
            errors.append(f"{reg_id}: actuele snapshot dekt de juridische grafiek niet")
            continue
        errors.extend(errors_for(history, reg_id, active_articles, set()))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", type=Path, required=True)
    parser.add_argument("--regulation")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--paragraph")
    scope.add_argument("--all-current-articles", action="store_true")
    parser.add_argument("--expect-change", action="append", default=[])
    args = parser.parse_args()
    history = load_json(args.history, {})
    if args.all_current_articles:
        if args.regulation or args.expect_change:
            parser.error("--all-current-articles kan niet worden gecombineerd met --regulation of --expect-change.")
        errors = complete_history_errors(history)
        description = "alle actuele artikelen van alle catalogusregelingen"
    else:
        if not args.regulation:
            parser.error("--paragraph vereist --regulation.")
        regulations = {item["id"]: item for item in load_regulations()}
        regulation = regulations.get(args.regulation.upper())
        if not regulation:
            parser.error(f"Onbekende regeling: {args.regulation}")
        graph = load_json(ROOT / "data" / "graph" / regulation["graph_file"], {})
        articles = article_numbers_in_paragraph(graph, args.paragraph)
        expected = {str(article).lower() for article in args.expect_change}
        errors = errors_for(history, regulation["id"], articles, expected)
        description = f"{regulation['id']} § {args.paragraph}, {len(articles)} artikelen"
    if errors:
        raise RuntimeError("; ".join(errors))
    print(f"Geverifieerde fallback-historie gecontroleerd: {description}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
