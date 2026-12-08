#!/usr/bin/env python3
"""Controleer dat alle kernbouwers exact dezelfde regelingcatalogus gebruiken."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

from regulation_catalog import load_regulations
import build_all
import build_back_references
import build_external_refs
import build_nvt_source_inventory
import build_regulation_publication_history
import download_all
import download_illustrations

catalog = load_regulations()
ids = {item["id"] for item in catalog}
expected_build = [(item["id"], item["bwb"], item["source_xml"], item["graph_file"]) for item in catalog]
expected_download = [(item["id"], item["bwb"], item["source_xml"]) for item in catalog]

assert build_all.REGS == expected_build, "De grafiekbouw gebruikt niet de centrale regelingcatalogus."
assert download_all.REGULATIONS == expected_download, "De bronophaal gebruikt niet de centrale regelingcatalogus."
assert build_external_refs.FILES == tuple(item["source_xml"] for item in catalog), "Het verwijzingenregister mist een catalogusbron."
assert build_back_references.FILES == {item["id"]: item["graph_file"] for item in catalog}, "Terugverwijzingen missen een catalogusgrafiek."
history_snapshot = (TOOLS / "verify_article_history_snapshots.py").read_text(encoding="utf-8")
assert "load_regulations" in history_snapshot and "REGS=" not in history_snapshot, (
    "Artikelhistorie moet de centrale regelingcatalogus gebruiken en geen vaste regelinglijst hebben."
)
assert build_nvt_source_inventory.REGS == {item["id"]: item["bwb"] for item in catalog}, "NvT-inventaris mist een catalogusregeling."
assert "REGS=" not in (TOOLS / "download_illustrations.py").read_text(encoding="utf-8"), (
    "Illustraties mogen geen afzonderlijke, vaste regelinglijst gebruiken."
)
assert set(build_regulation_publication_history.REGULATIONS) == ids, (
    "De publicatiehistorie moet voor elke nieuwe catalogusregeling expliciet worden ingericht."
)
runtime_source = (TOOLS / "verify_runtime.py").read_text(encoding="utf-8")
assert "load_regulations" in runtime_source and "expected=['ow'" not in runtime_source, (
    "De runtimecontrole moet alle catalogusgrafen controleren, zonder vaste zeven-regelingenlijst."
)
history_page = (ROOT / "regelgeving-historie.html").read_text(encoding="utf-8")
history_ui = (ROOT / "js" / "regulation-publication-history.js").read_text(encoding="utf-8")
assert "js/app-config.js" in history_page and "OWZ_CONFIG?.regulations" in history_ui, (
    "De geschiedenisinterface moet alle catalogusregelingen in de centrale volgorde tonen."
)
for item in catalog:
    assert (ROOT / "data" / "source" / item["source_xml"]).is_file(), f"{item['id']}: actuele XML ontbreekt."
    assert (ROOT / "data" / "graph" / item["graph_file"]).is_file(), f"{item['id']}: juridische grafiek ontbreekt."

print("Regelingcatalogus gecontroleerd: bronophaal, grafiekbouw, verwijzingen, historie en NvT gebruiken dezelfde set.")
