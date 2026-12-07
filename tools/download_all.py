#!/usr/bin/env python3
"""Haal uitsluitend de in de centrale catalogus geregistreerde BWB-bronnen op."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from regulation_catalog import load_regulations

BASE = Path(__file__).resolve().parent
APPROOT = BASE.parent
DATA = APPROOT / "data"
SOURCE = DATA / "source"
DOWN = BASE / "download_regeling.py"
REGULATIONS = [(item["id"], item["bwb"], item["source_xml"]) for item in load_regulations()]


def load_versions(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"schema_version": 1, "regulations": {}}


def official_version_date(xml_file: Path) -> str | None:
    """Geef de officiële geldigheidsdatum uit de opgehaalde BWB-XML."""
    try:
        root = ET.parse(xml_file).getroot()
        value = root.attrib.get("inwerkingtreding", "")
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return value
        source = root.attrib.get("bwb-ng-vast-deel", "")
        match = re.search(r"/(\d{4}-\d{2}-\d{2})/", source)
        return match.group(1) if match else None
    except (OSError, ET.ParseError):
        return None


def main() -> int:
    if not DOWN.exists():
        print(f"FOUT: downloader ontbreekt: {DOWN}")
        return 1
    SOURCE.mkdir(parents=True, exist_ok=True)
    version_file = DATA / "regulation_versions.json"
    versions = load_versions(version_file)
    versions.setdefault("schema_version", 1)
    versions.setdefault("regulations", {})
    peildatum = date.today().isoformat()
    failed, reused = [], []

    for rid, bwb, filename in REGULATIONS:
        target = SOURCE / filename
        print(f"\n[{rid}] API ophalen")
        print(f"  BWB-ID: {bwb}\n  Peildatum: {peildatum}\n  Doel: {target}")
        command = [sys.executable, str(DOWN), bwb, peildatum, str(target)]
        rc = 1
        for attempt in range(1, 4):
            print(f"  Poging {attempt}/3...")
            rc = subprocess.call(command, cwd=str(BASE))
            if rc == 0:
                break
            if attempt < 3:
                print(f"  Tijdelijke API-fout voor {rid}; opnieuw proberen...")
                time.sleep(2)
        if rc != 0:
            try:
                usable = target.is_file() and target.stat().st_size > 0 and bwb.encode("ascii") in target.read_bytes()[:200000]
            except OSError:
                usable = False
            if usable:
                reused.append(rid)
                print(f"  WAARSCHUWING: API {rid} code {rc}; bestaand XML-bestand blijft behouden.")
                continue
            failed.append((rid, rc))
            print(f"  FOUT: {rid} code {rc}; geen bruikbaar bestaand XML-bestand beschikbaar.")
            continue
        if not target.exists() or target.stat().st_size == 0:
            failed.append((rid, 3))
            print(f"  FOUT: XML niet aangemaakt: {target}")
            continue
        previous = versions["regulations"].get(rid, {})
        versions["regulations"][rid] = {
            "imported_on": peildatum,
            "official_version_date": official_version_date(target) or previous.get("official_version_date"),
            "bwb_id": bwb,
        }
        print(f"  GESLAAGD: {target}")

    if reused:
        print("Bestaande XML-bestanden hergebruikt na tijdelijke API-fout:", ", ".join(reused))
    if failed:
        print("API-ophalen mislukt en geen bruikbare XML beschikbaar voor:", ", ".join(f"{rid}(code {code})" for rid, code in failed))
        return 1
    version_file.write_text(json.dumps(versions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Versieoverzicht bijgewerkt:", version_file)
    print("Downloadfase voltooid in één cyclus (maximaal 3 pogingen per regeling).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
