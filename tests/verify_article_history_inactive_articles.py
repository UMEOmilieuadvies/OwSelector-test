#!/usr/bin/env python3
"""Artikelen zonder datum inwerkingtreding blijven wel in de historie-index."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("article_history_snapshot", ROOT / "tools" / "verify_article_history_snapshots.py")
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)

html = '''<div class="artikel" id="Hoofdstuk4_Artikel4.89"><a data-iwt-datum="" data-label-id="15437974">vergelijk</a><p>Tekst zonder datum inwerkingtreding.</p></div>'''
item = MODULE.article_metadata_from_html(html)["4.89"]
assert item["label_id"] == "15437974"
assert item["in_effect"] == ""
print("Officiële artikelen zonder datum inwerkingtreding blijven in de artikelhistorie opgenomen.")
