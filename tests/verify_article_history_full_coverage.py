#!/usr/bin/env python3
"""Elke actuele grafiekbepaling moet in de volledige artikelhistorie staan."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from regulation_catalog import load_regulations
from article_history_common import not_yet_in_force_articles

history = json.loads((ROOT / "data" / "article_history.json").read_text(encoding="utf-8"))
assert history.get("schema_version") == 3, "Volledige artikelhistorie vereist schema 3."
records = history.get("articles", {})
coverage = history.get("coverage", {})
states = history.get("current_snapshots", {})

for regulation in load_regulations():
    reg_id = regulation["id"]
    assert coverage.get(reg_id, {}).get("complete") is True, f"{reg_id}: volledige historische basis ontbreekt."
    graph = json.loads((ROOT / "data" / "graph" / regulation["graph_file"]).read_text(encoding="utf-8"))
    graph_articles = {
        str(node.get("number_display", node.get("number", ""))).strip().lower()
        for node in graph.get("nodes", []) if str(node.get("type", "")).lower() == "article"
    }
    pending = coverage.get(reg_id, {}).get("pending_articles", {})
    assert isinstance(pending, dict), f"{reg_id}: overzicht van nog niet geldende artikelen ontbreekt."
    current_numbers = {
        str(item.get("number", "")).lower()
        for item in states.get(reg_id, {}).get("articles", {}).values()
        if isinstance(item, dict)
    }
    expected_pending = {
        number: metadata for number, metadata in not_yet_in_force_articles(ROOT / "data" / "source" / regulation["source_xml"]).items()
        if number not in current_numbers
    }
    assert pending == expected_pending, f"{reg_id}: aangekondigde artikelen zijn niet transparant vastgelegd."
    record_articles = {
        str(record.get("article", "")).lower()
        for key, record in records.items()
        if key.startswith(reg_id + ":") and isinstance(record, dict)
    }
    state_articles = {
        str(item.get("number", "")).lower()
        for item in states.get(reg_id, {}).get("articles", {}).values()
        if isinstance(item, dict)
    }
    expected_active = graph_articles - set(pending)
    assert expected_active == record_articles, f"{reg_id}: grafiek en historie wijken af: ontbreekt={sorted(expected_active-record_articles)} extra={sorted(record_articles-expected_active)}"
    assert expected_active == state_articles, f"{reg_id}: grafiek en actuele snapshot wijken af: ontbreekt={sorted(expected_active-state_articles)} extra={sorted(state_articles-expected_active)}"

print("Volledige artikelhistorie dekt alle actuele artikelen van alle catalogusregelingen.")
