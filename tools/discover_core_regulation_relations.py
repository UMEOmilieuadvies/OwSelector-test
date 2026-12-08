#!/usr/bin/env python3
"""Classificeer officiële BWB-kandidaten op hun relatie met de kernregelingen.

Dit hulpmiddel is nadrukkelijk geen onderdeel van de dagelijkse websitebuild.
Het verwerkt alleen vooraf opgehaalde, officiële BWB-XML-bestanden en maakt
daarvan een controleerbaar beoordelingsbestand. Daardoor blijft een brede
zoektreffer uit de Wettenbank een kandidaat, totdat de juridische relatie is
gecontroleerd.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "data" / "relation-candidates"
DEFAULT_OUTPUT = ROOT / "review" / "core-regulation-relations.json"
CONFIG = ROOT / "js" / "app-config.js"
BWB_ID = re.compile(r"\bBWBR\d{7}\b", flags=re.IGNORECASE)
CONFIG_REGULATION = re.compile(
    r"\{id:'(?P<id>[A-Z0-9_]+)',name:'(?P<name>[^']+)',bwb:'(?P<bwb>BWBR\d{7})'",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True)
class CoreRegulation:
    key: str
    name: str
    bwb_id: str

    @property
    def lookup_name(self) -> str:
        """Verwijder alleen de afkorting tussen haakjes uit de zichtbare naam."""
        return re.sub(r"\s*\([^)]*\)\s*", " ", self.name).strip()


def clean(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def load_core_regulations(config_path: Path = CONFIG) -> tuple[CoreRegulation, ...]:
    """Lees de kernset uit de bestaande browserconfiguratie.

    De catalogus wordt dus niet nogmaals in dit hulpmiddel bijgehouden.
    """
    text = config_path.read_text(encoding="utf-8")
    regulations = tuple(
        CoreRegulation(
            key=match.group("id").upper(),
            name=match.group("name"),
            bwb_id=match.group("bwb").upper(),
        )
        for match in CONFIG_REGULATION.finditer(text)
    )
    if not regulations:
        raise ValueError(f"Geen kernregelingen gevonden in {config_path}")
    if len({item.bwb_id for item in regulations}) != len(regulations):
        raise ValueError("De browserconfiguratie bevat geen unieke BWB-identiteiten")
    return regulations


def text_of(element: ET.Element) -> str:
    return clean(" ".join(element.itertext()))


def first_text(root: ET.Element, wanted: str) -> str:
    for element in root.iter():
        if local_name(element.tag) == wanted:
            value = text_of(element)
            if value:
                return value
    return ""


def document_details(path: Path) -> tuple[str, str, str, str, ET.Element]:
    root = ET.parse(path).getroot()
    bwb_id = clean(root.get("bwb-id")).upper()
    if not BWB_ID.fullmatch(bwb_id):
        raise ValueError(f"{path}: geldig BWB-id ontbreekt in de XML-kop")
    regulation_type = ""
    for element in root.iter():
        if local_name(element.tag) == "wetgeving":
            regulation_type = clean(element.get("soort"))
            break
    title = first_text(root, "citeertitel") or first_text(root, "intitule") or path.stem
    effective_on = clean(root.get("inwerkingtreding"))
    return bwb_id, title, regulation_type, effective_on, root


def title_count(text: str, title: str) -> int:
    if not title:
        return 0
    return len(re.findall(rf"(?<![\w-]){re.escape(title)}(?![\w-])", text, flags=re.IGNORECASE))


def classify_document(path: Path, core: tuple[CoreRegulation, ...]) -> dict | None:
    """Return one evidence-led candidate, or None for a non-candidate."""
    bwb_id, title, regulation_type, effective_on, root = document_details(path)
    core_ids = {item.bwb_id for item in core}
    if bwb_id in core_ids:
        return None

    serialized = ET.tostring(root, encoding="unicode")
    visible_text = text_of(root)
    ids_in_attributes = {
        match.group(0).upper()
        for element in root.iter()
        for value in element.attrib.values()
        for match in BWB_ID.finditer(value)
    }
    evidence = []
    for item in core:
        formal_count = len(re.findall(re.escape(item.bwb_id), serialized, flags=re.IGNORECASE))
        formal_reference = item.bwb_id in ids_in_attributes or formal_count > 0
        named_count = title_count(visible_text, item.lookup_name)
        if not formal_reference and not named_count:
            continue
        match_types = []
        if formal_reference:
            match_types.append("formeel_bwb_id")
        if named_count:
            match_types.append("officiele_naam")
        evidence.append({
            "kernregeling": item.key,
            "kernregeling_bwb": item.bwb_id,
            "kernregeling_naam": item.name,
            "match_types": match_types,
            "formele_treffers": formal_count,
            "naamtreffers": named_count,
        })

    if not evidence:
        return None
    formal = any("formeel_bwb_id" in item["match_types"] for item in evidence)
    return {
        "bwb_id": bwb_id,
        "title": title,
        "type": regulation_type,
        "effective_on": effective_on,
        "source_file": path.name,
        "classification": "formele_relatie_controleren" if formal else "naamtreffer_handmatig_beoordelen",
        "confidence": "hoog" if formal else "beperkt",
        "reason": (
            "Een expliciet BWB-id van een kernregeling is aangetroffen. "
            "De juridische betekenis van de verwijzing moet nog worden beoordeeld."
            if formal
            else "Alleen een officiële regelingnaam is aangetroffen; dit kan ook een wijzigings- of achtergrondverwijzing zijn."
        ),
        "evidence": evidence,
    }


def scan_directory(source_dir: Path, core: tuple[CoreRegulation, ...]) -> list[dict]:
    candidates = []
    for path in sorted(source_dir.glob("*.xml")):
        try:
            candidate = classify_document(path, core)
        except (OSError, ET.ParseError, ValueError) as error:
            raise ValueError(f"{path.name}: {error}") from error
        if candidate:
            candidates.append(candidate)
            print(f"Kandidaat: {candidate['bwb_id']} — {candidate['title']} ({candidate['classification']})")
        else:
            print(f"Geen externe kandidaat: {path.name}")
    return candidates


def build_report(source_dir: Path, output: Path, config: Path = CONFIG) -> dict:
    core = load_core_regulations(config)
    if not source_dir.exists():
        raise FileNotFoundError(f"Bronmap ontbreekt: {source_dir}")
    xml_files = sorted(source_dir.glob("*.xml"))
    if not xml_files:
        raise FileNotFoundError(f"Geen XML-bestanden gevonden in: {source_dir}")
    print(f"Kernset geladen: {', '.join(item.key for item in core)}")
    print(f"Officiële kandidaatbestanden: {len(xml_files)}")
    candidates = scan_directory(source_dir, core)
    report = {
        "schema_version": 1,
        "generated_on": date.today().isoformat(),
        "scope": {
            "description": "Kandidaten uit officiële BWB-XML; geen automatische uitbreiding van de app.",
            "core_regulations": [item.__dict__ for item in core],
            "input_directory": str(source_dir),
            "files_scanned": len(xml_files),
        },
        "candidates": candidates,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Rapport geschreven: {output}")
    print(f"Te beoordelen kandidaten: {len(candidates)}")
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE, help="map met officiële BWB-XML-kandidaten")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="pad voor het JSON-beoordelingsrapport")
    parser.add_argument("--config", type=Path, default=CONFIG, help="bestaande browserconfiguratie met de kernset")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        build_report(args.source_dir, args.output, args.config)
    except (FileNotFoundError, ValueError) as error:
        print(f"FOUT: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
