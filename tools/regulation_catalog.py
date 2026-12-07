"""Lees en valideer de ene registratiebron voor de huidige regelingen."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "nvt_catalog.json"
REQUIRED = ("id", "name", "bwb", "source_xml", "graph_file")


def load_regulations() -> list[dict]:
    """Geef de catalogus terug nadat unieke technische en juridische sleutels zijn getoetst."""
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    regulations = data.get("regulations")
    if not isinstance(regulations, list) or not regulations:
        raise RuntimeError("De regelingcatalogus bevat geen regelingen.")
    seen = {key: set() for key in REQUIRED}
    result = []
    for item in regulations:
        if not isinstance(item, dict):
            raise RuntimeError("De regelingcatalogus bevat een ongeldige regel.")
        for key in REQUIRED:
            value = str(item.get(key, "")).strip()
            if not value:
                raise RuntimeError(f"Regeling zonder verplicht veld {key!r}.")
            if value in seen[key]:
                raise RuntimeError(f"Dubbele regelingwaarde voor {key}: {value!r}.")
            seen[key].add(value)
        if Path(item["source_xml"]).name != item["source_xml"]:
            raise RuntimeError(f"{item['id']}: source_xml moet een bestandsnaam zijn.")
        if Path(item["graph_file"]).name != item["graph_file"]:
            raise RuntimeError(f"{item['id']}: graph_file moet een bestandsnaam zijn.")
        originals = [doc for doc in item.get("documents", []) if not doc.get("kind")]
        if len(originals) != 1:
            raise RuntimeError(f"{item['id']}: precies één oorspronkelijke NvT is verplicht.")
        result.append(item)
    return result
