"""Regressiecontrole voor de officiële regelinghistorie."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("history", ROOT / "tools" / "build_regulation_publication_history.py")
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)

assert MODULE.iso_date("2026-12-01") == "2026-12-01"
assert MODULE.iso_date("1-12-2026") == "2026-12-01"
assert MODULE.iso_date("1 december 2026") == "2026-12-01"
assert MODULE.iso_date("onbekend") == ""
assert MODULE.linked_regulations("stb-2026-160", "Wijziging van het Besluit activiteiten leefomgeving en het Omgevingsbesluit") == ["BAL", "OB"]
assert MODULE.linked_regulations("stcrt-2024-17254", "Wijziging van de Omgevingsregeling") == ["OR"]
assert MODULE.linked_regulations("Gemeenteblad 2025, 3", "Melding Besluit activiteiten leefomgeving") == []
assert MODULE.linked_regulations("stb-2023-113", "Inwerkingtreding Omgevingswet") == list(MODULE.REGULATIONS)
assert MODULE.is_removed_publication("Deze publicatie is op verzoek van publicerende organisatie verwijderd.")
assert not MODULE.is_removed_publication("Deze officiële publicatie is nog beschikbaar.")
print("Officiële bron-, datum- en meerregelingkoppeling voor regelinghistorie is gecontroleerd.")
