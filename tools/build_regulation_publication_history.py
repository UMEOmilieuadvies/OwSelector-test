#!/usr/bin/env python3
"""Bouw de controleerbare officiële publicatiehistorie van de huidige regelingen.

De Wettenbank kan geautomatiseerde verzoeken afschermen. Deze bouwer gebruikt
daarom de officiële KOOP-SRU-catalogus voor metadata en controleert vervolgens
de officiële bekendmaking zelf. Een publicatie kan meerdere regelingen raken.
"""
from __future__ import annotations

import json
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from html import unescape
from pathlib import Path
from urllib.parse import quote
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "regulation_publication_history.json"
SRU = "https://repository.overheid.nl/sru?operation=searchRetrieve&version=2.0&x-connection=officielepublicaties"
OFFICIAL = "https://zoek.officielebekendmakingen.nl/{identifier}.html"
REGULATIONS = {
    "OW": ("Omgevingswet", "wet", "Omgevingswet"),
    "BAL": ("Besluit activiteiten leefomgeving (BAL)", "AMvB", "Besluit activiteiten leefomgeving"),
    "BBL": ("Besluit bouwwerken leefomgeving (BBL)", "AMvB", "Besluit bouwwerken leefomgeving"),
    "BKL": ("Besluit kwaliteit leefomgeving (BKL)", "AMvB", "Besluit kwaliteit leefomgeving"),
    "OB": ("Omgevingsbesluit (OB)", "AMvB", "Omgevingsbesluit"),
    "OR": ("Omgevingsregeling (OR)", "regeling", "Omgevingsregeling"),
    "IWO": ("Invoeringswet Omgevingswet", "wet", "Invoeringswet Omgevingswet"),
    "IBO": ("Invoeringsbesluit Omgevingswet (IBO)", "AMvB", "Invoeringsbesluit Omgevingswet"),
    "IRO": ("Invoeringsregeling Omgevingswet (IRO)", "regeling", "Invoeringsregeling Omgevingswet"),
    "BBK": ("Besluit bodemkwaliteit (Bbk)", "AMvB", "Besluit bodemkwaliteit"),
    "RBK": ("Regeling bodemkwaliteit 2022 (Rbk 2022)", "regeling", "Regeling bodemkwaliteit 2022"),
    "RBRG": ("Regeling beoordeling reinigbaarheid grond (Rbrg)", "regeling", "Regeling beoordeling reinigbaarheid grond"),
}
REGULATION_TITLES = {key: value[2] for key, value in REGULATIONS.items()}
ENTRY_DECREE, ENTRY_DATE = "stb-2023-113", "2024-01-01"
FOUNDING_SOURCES = {
    "stb-2016-156": "OW", "stb-2018-293": "BAL", "stb-2018-291": "BBL",
    "stb-2018-292": "BKL", "stb-2018-290": "OB", "stb-2020-172": "IWO",
    "stb-2020-400": "IBO", "stcrt-2020-64380": "IRO", "stb-2007-469": "BBK",
    "stcrt-2023-1338": "RBK", "stcrt-2006-145": "RBRG",
}
# Bronnen die door de historische catalogus niet altijd onder hun moderne
# regelingtype worden geïndexeerd. Deze gegevens zijn gecontroleerd tegen de
# officiële vindplaats en houden de basisregel ook zichtbaar wanneer de SRU
# voor een oude Staatscourant-publicatie geen record teruggeeft.
FOUNDING_RECORDS = {
    "IBO": {
        "source": "stb-2020-400", "published_date": "2020-10-28", "effective_date": "2024-01-01",
        "subject": "Besluit van 16 september 2020 tot aanvulling en wijziging van de Omgevingswetregelgeving (Invoeringsbesluit Omgevingswet)",
    },
    "IRO": {
        "source": "stcrt-2020-64380", "published_date": "2020-12-03", "effective_date": "2024-01-01",
        "subject": "Regeling van 1 december 2020 tot aanvulling en wijziging van de Omgevingsregeling (Invoeringsregeling Omgevingswet)",
    },
    "BBK": {
        "source": "stb-2007-469", "published_date": "2007-12-03", "effective_date": "2008-01-01",
        "subject": "Besluit van 22 november 2007, houdende regels inzake de kwaliteit van de bodem (Besluit bodemkwaliteit)",
    },
    "RBK": {
        "source": "stcrt-2023-1338", "published_date": "2023-01-19", "effective_date": "2024-01-01",
        "subject": "Regeling van 18 november 2022, houdende vaststelling van de Regeling bodemkwaliteit 2022",
    },
    "RBRG": {
        "source": "stcrt-2006-145-p15-SC76076", "published_date": "2006-07-28", "effective_date": "2006-07-30",
        "subject": "Regeling van 12 juli 2006, houdende Regeling beoordeling reinigbaarheid van grond",
    },
}
MONTHS = {
    "januari": 1, "februari": 2, "maart": 3, "april": 4, "mei": 5,
    "juni": 6, "juli": 7, "augustus": 8, "september": 9,
    "oktober": 10, "november": 11, "december": 12,
}


def clean(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def iso_date(value: object) -> str:
    raw = clean(value).lower()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return raw
    match = re.fullmatch(r"(\d{1,2})-(\d{1,2})-(\d{4})", raw)
    if match:
        day, month, year = match.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    match = re.search(r"(\d{1,2})\s+([a-z]+)\s+(\d{4})", raw)
    if match and match.group(2) in MONTHS:
        day, month, year = match.groups()
        return f"{year}-{MONTHS[month]:02d}-{int(day):02d}"
    return ""


class OfficialSourceUnavailable(RuntimeError):
    """Tijdelijke onbereikbaarheid van een officiële bron."""


def fetch_bytes(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "OwSelector-official-history/1.0"})
    last_error: Exception | None = None
    # De officiële publicatieserver kan bij een korte piek een 504 geven.
    # Een beperkt aantal herhaalpogingen voorkomt zowel dataverlies als een
    # onnodige workflowfout; daarna faalt de gehele bouw veilig.
    for attempt in range(4):
        try:
            with urlopen(request, timeout=75) as response:  # nosec B310: fixed official hosts
                return response.read()
        except HTTPError as error:
            if error.code not in {408, 429, 500, 502, 503, 504}:
                raise
            last_error = error
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
        except (URLError, TimeoutError) as error:
            last_error = error
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
    raise OfficialSourceUnavailable(f"Officiële bron bleef onbereikbaar: {last_error}")


def fetch(url: str) -> str:
    return fetch_bytes(url).decode("utf-8", "replace")


def local(node: ET.Element, name: str) -> str:
    for child in node.iter():
        if child.tag.rsplit("}", 1)[-1] == name and clean(child.text):
            return clean(child.text)
    return ""


def local_all(node: ET.Element, name: str) -> list[str]:
    return [clean(child.text) for child in node.iter() if child.tag.rsplit("}", 1)[-1] == name and clean(child.text)]


def sru_records(query: str) -> list[dict[str, str]]:
    """Lees alle resultaten van één smalle officiële catalogusquery."""
    start, records = 1, []
    while True:
        url = f"{SRU}&maximumRecords=100&startRecord={start}&query={quote(query)}"
        root = ET.fromstring(fetch(url))
        total = int(local(root, "numberOfRecords") or "0")
        for record_data in root.iter():
            if record_data.tag.rsplit("}", 1)[-1] != "recordData":
                continue
            identifier = local(record_data, "identifier").lower()
            if not re.fullmatch(r"(?:stb|stcrt)-\d{4}-\d+(?:-n\d+)?", identifier):
                continue
            records.append({
                "identifier": identifier,
                "title": local(record_data, "title"),
                "published_date": iso_date(local(record_data, "available") or local(record_data, "issued")),
                "odt_url": next((url for url in local_all(record_data, "itemUrl") if "/odt/" in url and url.endswith(".odt")), ""),
                "document_url": local(record_data, "url") or local(record_data, "preferredUrl"),
            })
        if start + 100 > total:
            break
        start += 100
    return list({item["identifier"]: item for item in records}.values())


def html_text(value: str) -> str:
    value = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", value, flags=re.I)
    return clean(unescape(re.sub(r"<[^>]+>", " ", value)))


def odt_effective_dates(identifier: str, odt_url: str = "") -> list[str]:
    """Lees alleen de inwerkingtredingsalinea's uit de officiële ODT."""
    kind, year, _ = identifier.split("-", 2)
    url = odt_url or f"https://repository.overheid.nl/frbr/officielepublicaties/{kind}/{year}/{identifier}/1/odt/{identifier}.odt"
    with zipfile.ZipFile(BytesIO(fetch_bytes(url))) as archive:
        dates: list[str] = []
        with archive.open("content.xml") as content:
            for _, element in ET.iterparse(content, events=("end",)):
                text = clean(" ".join(element.itertext()))
                lower = text.lower()
                if "werking" in lower and ("treedt" in lower or "inwerkingtreding" in lower):
                    dates.extend(iso_date(value) for value in re.findall(r"\d{1,2}\s+[a-z]+\s+\d{4}", text, re.I))
                element.clear()
    return sorted({value for value in dates if value})


def text_effective_dates(text: str) -> list[str]:
    """Zoek alleen korte zinnen rond een inwerkingtredingsbepaling."""
    dates: list[str] = []
    for sentence in re.findall(r"[^.]{0,500}(?:treedt|treden|inwerkingtreding)[^.]{0,500}\.", text, re.I):
        if "werking" in sentence.lower():
            dates.extend(iso_date(value) for value in re.findall(r"\d{1,2}\s+[a-z]+\s+\d{4}", sentence, re.I))
    return sorted({value for value in dates if value})


def is_removed_publication(text: str) -> bool:
    """Herken de officiële melding dat een publicatie is verwijderd."""
    return "publicatie is op verzoek van publicerende organisatie verwijderd" in clean(text).lower()


def linked_regulations(source: str, title: str, change_text: str = "") -> list[str]:
    source_id = clean(source).lower()
    if not source_id.startswith(("stb-", "stcrt-", "staatsblad", "staatscourant")):
        return []
    if source_id.startswith(ENTRY_DECREE):
        return list(REGULATIONS)
    text = (clean(title) + " " + clean(change_text)).lower()
    return [key for key, name in REGULATION_TITLES.items() if name.lower() in text]


def record_key(item: dict[str, str]) -> str:
    return f"{item['regulation']}|{item['source']}|{item['effective_date']}"


def load_previous() -> dict:
    try:
        return json.loads(OUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main() -> None:
    previous = load_previous()
    previous_entries = previous.get("entries", {}) if isinstance(previous.get("entries"), dict) else {}
    initialized = bool(previous.get("initialized"))
    candidates: dict[str, dict[str, str]] = {}
    for _, (_, kind, title) in REGULATIONS.items():
        for item in sru_records(f'dt.type="{kind}" and dt.title all "{title}"'):
            candidates[item["identifier"]] = item
    if ENTRY_DECREE not in candidates:
        for item in sru_records(f'dt.identifier="{ENTRY_DECREE}"'):
            candidates[item["identifier"]] = item
    for reg_id, founding in FOUNDING_RECORDS.items():
        identifier = founding["source"].lower()
        candidates.setdefault(identifier, {
            "identifier": identifier,
            "title": founding["subject"],
            "published_date": founding["published_date"],
            "odt_url": "",
            "document_url": OFFICIAL.format(identifier=identifier),
        })
    print(f"Regelinghistorie: {len(candidates)} officiële kandidaatpublicaties controleren...", flush=True)

    entries: dict[str, list[dict[str, str]]] = {key: [] for key in REGULATIONS}
    failures: list[str] = []
    # Een officiële bekendmaking verandert niet. Eerder gecontroleerde bronnen
    # worden daarom uit de gepubliceerde historie hergebruikt; alleen nieuwe
    # publicaties worden opnieuw opgehaald en gecontroleerd.
    cached: dict[str, list[dict[str, str]]] = {}
    for values in previous_entries.values():
        if isinstance(values, list):
            for item in values:
                if isinstance(item, dict) and item.get("source"):
                    cached.setdefault(clean(item["source"]).lower(), []).append(item)
    checked: dict[str, tuple[list[str], list[str], bool]] = {}
    removed_sources: list[str] = []
    missing = [key for key in candidates if key not in cached]
    print(f"Regelinghistorie: {len(candidates)} officiële kandidaatpublicaties; {len(missing)} nieuw te controleren.", flush=True)
    def inspect(identifier: str) -> tuple[str, list[str], bool]:
        meta = candidates[identifier]
        if meta.get("odt_url"):
            return identifier, odt_effective_dates(identifier, meta["odt_url"]), False
        text = html_text(fetch(meta["document_url"]))
        if is_removed_publication(text):
            return identifier, [], True
        return identifier, text_effective_dates(text), False
    # Drie parallelle controles blijven ruim onder de capaciteit van de
    # publieke bron en voorkomen dat een piek als bronuitval wordt uitgelegd.
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(inspect, identifier): identifier for identifier in missing}
        for future in as_completed(futures):
            identifier = futures[future]
            try:
                _, dates, removed = future.result()
            except Exception as error:
                failures.append(f"{identifier}: {error}")
                continue
            meta = candidates[identifier]
            checked[identifier] = (linked_regulations(identifier, meta["title"]), dates, removed)
            if removed:
                removed_sources.append(identifier)
    for identifier, meta in sorted(candidates.items()):
        if identifier in cached:
            for item in cached[identifier]:
                if item.get("regulation") in REGULATIONS:
                    entries[item["regulation"]].append(item)
            continue
        source_url = OFFICIAL.format(identifier=identifier)
        if identifier in FOUNDING_SOURCES:
            linked, dates, effective_source = [FOUNDING_SOURCES[identifier]], [ENTRY_DATE], ENTRY_DECREE.upper()
        elif identifier == ENTRY_DECREE:
            linked, dates, effective_source = list(REGULATIONS), [ENTRY_DATE], identifier.upper()
        else:
            linked, dates, _ = checked.get(identifier, ([], [], False))
            effective_source = identifier.upper()
        if not linked:
            continue
        if not dates:
            dates, effective_source = [""], ""
        for reg_id in linked:
            for effective in dates:
                item = {
                    "regulation": reg_id, "regulation_name": REGULATIONS[reg_id][0],
                    "subject": meta["title"], "summary": "",
                    "published_date": meta["published_date"], "effective_date": effective,
                    "source": identifier.upper(), "source_url": source_url,
                    "effective_source": effective_source,
                }
                item["id"] = record_key(item)
                entries[reg_id].append(item)

    # Vul voor de nieuw toegevoegde regelingen altijd de gecontroleerde
    # oorspronkelijke publicatie aan. Dit voorkomt dat een oude bronvariant
    # of een eerder gecachte koppeling de historie per regeling leeg laat.
    for reg_id, founding in FOUNDING_RECORDS.items():
        source = founding["source"].upper()
        if any(item.get("source") == source for item in entries[reg_id]):
            continue
        item = {
            "regulation": reg_id,
            "regulation_name": REGULATIONS[reg_id][0],
            "subject": founding["subject"],
            "summary": "",
            "published_date": founding["published_date"],
            "effective_date": founding["effective_date"],
            "source": source,
            "source_url": OFFICIAL.format(identifier=founding["source"]),
            "effective_source": source,
        }
        item["id"] = record_key(item)
        entries[reg_id].append(item)

    for reg_id in entries:
        entries[reg_id] = sorted({item["id"]: item for item in entries[reg_id]}.values(), key=lambda item: (item["effective_date"], item["published_date"], item["source"]), reverse=True)
    if failures and not initialized:
        raise RuntimeError("Eerste historische vulling onvolledig: " + " | ".join(failures))
    if not all(entries.values()):
        missing = ", ".join(key for key, value in entries.items() if not value)
        raise RuntimeError(f"Geen volledig gecontroleerde historie voor: {missing}")
    old_ids = {item.get("id") for values in previous_entries.values() if isinstance(values, list) for item in values if isinstance(item, dict)}
    all_items = [item for values in entries.values() for item in values]
    new_entries = [] if not initialized else [item for item in all_items if item["id"] not in old_ids]
    payload = {
        "schema_version": 2, "initialized": True,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "history_scope": "Alle officiële publicaties van de huidige regelingen; inclusief publicaties van vóór 1 januari 2024.",
        "entries": entries, "new_entries": new_entries, "source_failures": failures,
        "excluded_sources": [{"source": item.upper(), "reason": "Officiële publicatie verwijderd"} for item in sorted(removed_sources)],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Regelinghistorie: {len(all_items)} gecontroleerde records; {len(new_entries)} nieuw; {len(failures)} tijdelijke bronfouten.")


if __name__ == "__main__":
    try:
        main()
    except OfficialSourceUnavailable as error:
        print(f"OFFICIAL_SOURCE_UNAVAILABLE: {error}", flush=True)
        raise SystemExit(75) from error
