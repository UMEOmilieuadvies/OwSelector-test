#!/usr/bin/env python3
"""Gedragstest voor de conservatieve BWB-relatieclassificatie."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "discover_core_regulation_relations.py"
SPEC = importlib.util.spec_from_file_location("relation_discovery", TOOL)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


with tempfile.TemporaryDirectory() as directory:
    sandbox = Path(directory)
    config = sandbox / "app-config.js"
    source = sandbox / "source"
    output = sandbox / "report.json"
    source.mkdir()
    write(config, """const CONFIG={regulations:[
      {id:'OW',name:'Omgevingswet',bwb:'BWBR0037885',file:'ow.json'},
      {id:'BAL',name:'Besluit activiteiten leefomgeving (BAL)',bwb:'BWBR0041330',file:'bal.json'}
    ]};""")
    write(source / "formeel.xml", """<toestand bwb-id="BWBR0099999" inwerkingtreding="2026-01-01">
      <wetgeving soort="ministeriele-regeling"><citeertitel>Formele kandidaat</citeertitel>
      <extref bwb-id="BWBR0041330">artikel 3.1 Bal</extref></wetgeving></toestand>""")
    write(source / "naam.xml", """<toestand bwb-id="BWBR0088888" inwerkingtreding="2026-01-01">
      <wetgeving soort="ministeriele-regeling"><citeertitel>Naamkandidaat</citeertitel>
      <al>Deze regeling sluit aan bij de Omgevingswet.</al></wetgeving></toestand>""")
    write(source / "kern.xml", """<toestand bwb-id="BWBR0037885" inwerkingtreding="2026-01-01">
      <wetgeving soort="wet"><citeertitel>Omgevingswet</citeertitel></wetgeving></toestand>""")

    report = MODULE.build_report(source, output, config)
    candidates = {item["bwb_id"]: item for item in report["candidates"]}
    assert set(candidates) == {"BWBR0099999", "BWBR0088888"}
    assert candidates["BWBR0099999"]["classification"] == "formele_relatie_controleren"
    assert candidates["BWBR0099999"]["confidence"] == "hoog"
    assert candidates["BWBR0088888"]["classification"] == "naamtreffer_handmatig_beoordelen"
    assert candidates["BWBR0088888"]["confidence"] == "beperkt"
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved["scope"]["files_scanned"] == 3

print("Relatieclassificatie is gecontroleerd: formele verwijzingen en naamtreffers blijven gescheiden.")
