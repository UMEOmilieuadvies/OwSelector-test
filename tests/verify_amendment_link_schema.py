#!/usr/bin/env python3
"""Controleer de verplichte bron- en scoperegels voor elke wijzigings-NvT."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
catalog = json.loads((ROOT / "nvt_catalog.json").read_text(encoding="utf-8"))
actual_regulations = {item["id"] for item in catalog["regulations"]}
assert actual_regulations, "De NvT-catalogus bevat geen regelingen."
assert len(actual_regulations) == len(catalog["regulations"]), "De NvT-catalogus bevat dubbele regelingcodes."
expected_outputs = set()
source_files = set()

for regulation in catalog["regulations"]:
    source_file = regulation.get("source_xml", "")
    assert source_file and source_file not in source_files, f"{regulation['id']}: bron-XML ontbreekt of is dubbel."
    assert (ROOT / "data" / "source" / source_file).is_file(), f"{regulation['id']}: actuele bron-XML ontbreekt."
    source_files.add(source_file)
    originals = [item for item in regulation.get("documents", []) if not item.get("kind")]
    assert len(originals) == 1, f"{regulation['id']}: precies één oorspronkelijke NvT is verplicht."
    amendments = [item for item in regulation.get("documents", []) if item.get("kind") == "amendment"]
    if not amendments:
        continue

    output = ROOT / "data" / f"article_notes_{regulation['id'].lower()}_amendments.json"
    expected_outputs.add(output.name)
    assert output.exists(), f"{regulation['id']}: gegenereerde wijzigingskoppelingen ontbreken."
    generated = json.loads(output.read_text(encoding="utf-8"))
    assert generated.get("regulation") == regulation["id"], f"{output.name}: verkeerde regeling."

    for document in amendments:
        check = document.get("verification", {})
        assert check.get("status") == "verified", f"{document['file']}: bron is niet geverifieerd."
        assert document["url"].startswith("https://zoek.officielebekendmakingen.nl/"), (
            f"{document['file']}: bron is niet officieel."
        )
        assert regulation["id"] in check.get("applies_to", []), (
            f"{document['file']}: regeling ontbreekt in de broncontrole."
        )
        assert check.get("article"), f"{document['file']}: regressieartikel ontbreekt."
        assert check.get("contains"), f"{document['file']}: herkenningspassage ontbreekt."
        mode = check.get("mode")
        assert mode in {"scoped", "juridical_heading"}, f"{document['file']}: verificatiemodus ontbreekt."
        if mode == "scoped":
            scopes = [bool(check.get("target_articles")), bool(check.get("target_paragraphs"))]
            assert sum(scopes) == 1, f"{document['file']}: precies één juridische scope is verplicht."

        matching = [
            note
            for notes in generated.get("articles", {}).values()
            for note in notes
            if note.get("url", "").split("#", 1)[0] == document["url"]
        ]
        assert matching, f"{document['file']}: bron heeft geen actuele koppeling."
        assert all(note.get("source_location_status") == "exact" for note in matching), (
            f"{document['file']}: onzekere bronlocatie mag niet worden gepubliceerd."
        )

actual_outputs = {path.name for path in (ROOT / "data").glob("article_notes_*_amendments.json")}
assert actual_outputs == expected_outputs, (
    "Een wijzigingsbronbestand zonder expliciete catalogusbron mag niet bestaan."
)

print("Wijzigings-NvT-schema gecontroleerd: alle gepubliceerde bronnen zijn officieel, gescoped en regressiegetest.")
