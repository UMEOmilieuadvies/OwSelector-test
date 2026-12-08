#!/usr/bin/env python3
"""Controleer artikelhistorie via officiële versievergelijking van wetten.nl.

Het wijzigingenoverzicht op de artikel-informatiepagina is niet altijd een
retrospectieve historie: een later inhoudelijk gewijzigd artikel kan daar toch
"geen wijzigingen" tonen. Dit hulpmiddel gebruikt daarom de officiële
``regeling-versies``-service van wetten.nl en vergelijkt de compacte
artikelafdrukken zelf. Alleen met ``--write-history`` schrijft het een
volledig geverifieerde index weg, nadat de volledige broncontrole slaagt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from html import unescape
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from article_history_common import article_numbers_in_paragraph, clean, load_json
from regulation_catalog import load_regulations

WETTEN = "https://wetten.overheid.nl"
VERSIONS = WETTEN + "/regeling-versies?"
USER_AGENT = "Omgevingswet-Zoeker-history-audit/1.0"


class OfficialSourceUnavailable(RuntimeError):
    """De officiële bron is tijdelijk niet bereikbaar; geen inhoudelijke fout."""


def fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json"})
    try:
        with urlopen(request, timeout=60) as response:  # nosec B310: fixed official host
            return response.read().decode("utf-8", "replace")
    except HTTPError as error:
        if error.code in {408, 429, 500, 502, 503, 504}:
            raise OfficialSourceUnavailable(f"{url}: HTTP {error.code}") from error
        raise
    except URLError as error:
        raise OfficialSourceUnavailable(f"{url}: {error}") from error


def official_page(bwb: str, version: str, route: str = "") -> str:
    suffix = f"/{route}" if route else ""
    return f"{WETTEN}/{bwb}/{version}/0{suffix}"


def article_metadata_from_html(html: str) -> dict[str, dict[str, str]]:
    """Lees routes en stabiele artikel-ID's uit één officiële regelingversie."""
    markers = list(re.finditer(r'<div class="artikel" id="([^"]+)">', html))
    result: dict[str, dict[str, str]] = {}
    for position, marker in enumerate(markers):
        route = unescape(marker.group(1))
        number_match = re.search(r"_Artikel([0-9]+(?:\.[0-9]+)*(?:[a-z]+)?)$", route, re.I)
        if not number_match:
            continue
        end = markers[position + 1].start() if position + 1 < len(markers) else len(html)
        block = html[marker.start():end]
        iwt = re.search(r'data-iwt-datum="([0-9]{4}-[0-9]{2}-[0-9]{2})"', block)
        label = re.search(r'data-label-id="([0-9]+)"', block)
        if iwt and label:
            result[number_match.group(1).lower()] = {
                "number": number_match.group(1).lower(),
                "route": route.replace("_", "/"),
                "in_effect": iwt.group(1),
                "label_id": label.group(1),
            }
    return result


def article_metadata_for_version(bwb: str, version: str) -> dict[str, dict[str, str]]:
    return article_metadata_from_html(fetch(official_page(bwb, version)))


def article_versions(bwb: str, in_effect: str, label_id: str) -> list[str]:
    raw = fetch(VERSIONS + urlencode({"bwb-id": bwb, "iwt-datum": in_effect, "label-id": label_id}))
    data = json.loads(raw)
    values = data.get("versies", [])
    if not isinstance(values, list) or not all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)) for value in values):
        raise RuntimeError("Ongeldige officiële artikelversielijst.")
    return sorted({str(value) for value in values})


def printable_article_text(bwb: str, version: str, route: str, article: str) -> str:
    html = fetch(official_page(bwb, version, route) + "/afdrukken")
    html = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", html, flags=re.I)
    text = clean(unescape(re.sub(r"<[^>]+>", " ", html)))
    positions = [match.start() for match in re.finditer(rf"Artikel\s+{re.escape(article)}\.", text, re.I)]
    if not positions:
        raise RuntimeError(f"Artikel {article} ontbreekt in officiële afdrukversie {version}.")
    # De laatste treff er is de wettekst; eerdere treffers kunnen in navigatie staan.
    return text[positions[-1]:]


def fingerprint(text: str) -> str:
    return hashlib.sha256(clean(text).encode("utf-8")).hexdigest()


def comparison_url(bwb: str, newer: str, older: str, route: str) -> str:
    compared = quote(f"{bwb}?g={older}", safe="")
    return f"{official_page(bwb, newer)}?VergelijkMet={compared}#{route.replace('/', '_')}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--regulation", required=True, help="regeling-ID uit nvt_catalog.json, bijvoorbeeld BAL")
    parser.add_argument("--paragraph", required=True, help="huidige paragraaf, bijvoorbeeld 4.119")
    parser.add_argument("--expect-change", action="append", default=[], help="artikelnummer waarvoor minimaal één tekstwijziging moet worden gevonden")
    parser.add_argument("--write-history", action="store_true", help="schrijf uitsluitend geverifieerde historie voor deze scope")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "article_history.json", help="doelbestand bij --write-history")
    args = parser.parse_args()

    regulations = {item["id"]: item for item in load_regulations()}
    regulation = regulations.get(args.regulation.upper())
    if not regulation:
        parser.error(f"Onbekende regeling: {args.regulation}")
    versions = load_json(ROOT / "data" / "regulation_versions.json", {}).get("regulations", {})
    current_version = str(versions.get(regulation["id"], {}).get("official_version_date", ""))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", current_version):
        raise RuntimeError(f"{regulation['id']}: actuele officiële versiedatum ontbreekt.")

    graph = load_json(ROOT / "data" / "graph" / regulation["graph_file"], {})
    articles = sorted(article_numbers_in_paragraph(graph, args.paragraph))
    metadata_by_version = {current_version: article_metadata_for_version(regulation["bwb"], current_version)}
    metadata = metadata_by_version[current_version]
    missing = sorted(set(articles) - set(metadata))
    if missing:
        raise RuntimeError(f"{regulation['id']} § {args.paragraph}: artikelmetadata ontbreekt voor {', '.join(missing)}.")

    changes: dict[str, list[str]] = {}
    verified_records: dict[str, dict] = {}
    print(f"Officiële versieproef {regulation['id']} § {args.paragraph}: {len(articles)} artikelen.", flush=True)
    for article in articles:
        item = metadata[article]
        prior_versions = [version for version in article_versions(regulation["bwb"], item["in_effect"], item["label_id"]) if version < current_version]
        timeline = sorted(set(prior_versions + [current_version]))
        snapshots = []
        for version in timeline:
            if version not in metadata_by_version:
                metadata_by_version[version] = article_metadata_for_version(regulation["bwb"], version)
            historic = metadata_by_version[version]
            # Dezelfde juridische bepaling kan na een wijziging onder een andere
            # paragraaf hangen. Het label-id van wetten.nl blijft daarbij de
            # betrouwbare identiteit; het zichtbare pad is slechts versiegebonden.
            version_item = next((candidate for candidate in historic.values() if candidate["label_id"] == item["label_id"]), None)
            text = printable_article_text(regulation["bwb"], version, version_item["route"], version_item["number"]) if version_item else ""
            snapshots.append((version, version_item, text))

        entries = []
        for (older, old_item, old_text), (newer, new_item, new_text) in zip(snapshots, snapshots[1:]):
            if not old_item and new_item:
                change_type, subject = "ingevoerd", "Artikel ingevoerd"
            elif old_item and not new_item:
                continue
            elif fingerprint(old_text) != fingerprint(new_text):
                change_type, subject = "gewijzigd", "Artikeltekst gewijzigd"
            else:
                continue
            entries.append({
                "effective_date": new_item["in_effect"],
                "published_date": "",
                "signed_date": "",
                "source": "Wetten.nl — officiële tekstvergelijking",
                "source_url": comparison_url(regulation["bwb"], newer, older, new_item["route"]),
                "subject": f"{subject} ten opzichte van versie {older}",
                "change_type": change_type,
                "from_version": older,
                "to_version": newer,
            })
        changes[article] = [entry["from_version"] for entry in entries]
        verified_records[f"{regulation['id']}:{article}"] = {
            "regulation": regulation["id"],
            "article": article,
            "official_url": official_page(regulation["bwb"], current_version, item["route"]),
            "verification": "official_text_comparison",
            "history_method": "official_article_versions",
            "modification_count": len(entries),
            "entries": entries,
        }
        label = ", ".join(changes[article]) if changes[article] else "geen afwijkende eerdere versie"
        print(f"{regulation['id']}:{article}: {label}")

    expected = {str(article).lower() for article in args.expect_change}
    missing_expected = sorted(article for article in expected if not changes.get(article))
    if missing_expected:
        raise RuntimeError("Verwachte inhoudelijke wijziging niet vastgesteld voor: " + ", ".join(missing_expected))
    found = sum(bool(value) for value in changes.values())
    if args.write_history:
        existing = load_json(args.output, {})
        existing_records = existing.get("articles", {}) if isinstance(existing.get("articles"), dict) else {}
        # Oude records uit het vroegere wijzigingenoverzicht zijn niet
        # vergelijkbaar geverifieerd en mogen niet als nulhistorie terugkomen.
        retained = {
            key: value for key, value in existing_records.items()
            if isinstance(value, dict) and value.get("verification") == "official_text_comparison"
        }
        retained.update(verified_records)
        payload = {
            "schema_version": 2,
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "articles": dict(sorted(retained.items())),
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"Geverifieerde artikelhistorie geschreven: {len(verified_records)} artikelen in deze scope.")
    print(f"Geslaagd: {found} van {len(articles)} artikelen hebben een officiële afwijkende eerdere versie.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OfficialSourceUnavailable as error:
        print(f"OFFICIAL_SOURCE_UNAVAILABLE: {error}", file=sys.stderr)
        raise SystemExit(75) from error
