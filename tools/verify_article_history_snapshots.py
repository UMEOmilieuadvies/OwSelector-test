#!/usr/bin/env python3
"""Bouw geverifieerde artikelhistorie uit officiële regelingversies.

Een ``--full-backfill`` vergelijkt alle historische versies van een regeling
één keer. Daarna vergelijkt ``--incremental`` uitsluitend een nieuwe versie met
de laatst geverifieerde, compacte artikelvingerafdrukken.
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

from article_history_common import article_numbers_in_paragraph, clean, load_json, not_yet_in_force_articles
from regulation_catalog import load_regulations

WETTEN = "https://wetten.overheid.nl"
VERSIONS = WETTEN + "/regeling-versies?"
USER_AGENT = "Omgevingswet-Zoeker-history-audit/2.0"
SNAPSHOT_SCHEMA = 3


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
    except (URLError, TimeoutError, ConnectionError) as error:
        raise OfficialSourceUnavailable(f"{url}: {error}") from error


def official_page(bwb: str, version: str, route: str = "") -> str:
    return f"{WETTEN}/{bwb}/{version}/0" + (f"/{route}" if route else "")


def fingerprint(text: str) -> str:
    return hashlib.sha256(clean(text).encode("utf-8")).hexdigest()


def route_from_anchor(anchor: str) -> str:
    """HTML-scheidingstekens worden paden; numerieke bron-ID's blijven intact."""
    return re.sub(r"_(?=[A-Za-z])", "/", anchor)


def article_metadata_from_html(html: str) -> dict[str, dict[str, str]]:
    """Lees routes, stabiele Wetten.nl-ID's en tekstvingerafdrukken uit één versie."""
    markers = list(re.finditer(r'<div class="artikel" id="([^"]+)">', html))
    result: dict[str, dict[str, str]] = {}
    for position, marker in enumerate(markers):
        route = unescape(marker.group(1))
        # Onder de Omgevingswet komen ook nummers voor als 17a.1, 2.a1 en
        # 10.42c3. De technische route is leidend, niet alleen het gangbare
        # patroon met cijfers en één letter aan het einde.
        number_match = re.search(r"_Artikel([0-9][0-9a-z]*(?:\.[0-9a-z]+)*)$", route, re.I)
        if not number_match:
            continue
        end = markers[position + 1].start() if position + 1 < len(markers) else len(html)
        block = html[marker.start():end]
        iwt = re.search(r'data-iwt-datum="([0-9]{4}-[0-9]{2}-[0-9]{2})"', block)
        label = re.search(r'data-label-id="([0-9]+)"', block)
        if not label:
            continue
        number = number_match.group(1).lower()
        text = clean(unescape(re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>", " ", block, flags=re.I)))
        result[number] = {
            "number": number,
            "route": route_from_anchor(route),
            # Een regelingversie kan ook een artikel bevatten dat officieel
            # bekend is gemaakt maar nog niet in werking is getreden. Het
            # artikel hoort dan wel in de controle, maar zonder verzonnen datum.
            "in_effect": iwt.group(1) if iwt and iwt.group(1) else "",
            "label_id": label.group(1),
            "fingerprint": fingerprint(text),
        }
    return result


def cache_path(cache_dir: Path, regulation_id: str, version: str) -> Path:
    return cache_dir / regulation_id.lower() / f"{version}.json"


def regulation_snapshot(regulation: dict, version: str, cache_dir: Path) -> dict[str, dict[str, str]]:
    path = cache_path(cache_dir, regulation["id"], version)
    cached = load_json(path, {})
    articles = cached.get("articles") if cached.get("snapshot_schema") == SNAPSHOT_SCHEMA and cached.get("bwb") == regulation["bwb"] and cached.get("version") == version else None
    if isinstance(articles, dict) and articles:
        for item in articles.values():
            if isinstance(item, dict) and isinstance(item.get("route"), str):
                item["route"] = route_from_anchor(item["route"].replace("/", "_"))
        return articles
    articles = article_metadata_from_html(fetch(official_page(regulation["bwb"], version)))
    if not articles:
        raise RuntimeError(f"{regulation['id']} {version}: officiële regelingversie bevat geen herkenbare artikelen.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"snapshot_schema": SNAPSHOT_SCHEMA, "bwb": regulation["bwb"], "version": version, "articles": articles}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return articles


def official_versions(regulation: dict, current_version: str) -> list[str]:
    raw = fetch(VERSIONS + urlencode({"bwb-id": regulation["bwb"], "iwt-datum": current_version}))
    values = json.loads(raw).get("versies", [])
    if not isinstance(values, list) or not all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)) for value in values):
        raise RuntimeError(f"{regulation['id']}: ongeldige officiële regelingversielijst.")
    return sorted({str(value) for value in values if str(value) <= current_version} | {current_version})


def comparison_url(bwb: str, newer: str, older: str, route: str) -> str:
    compared = quote(f"{bwb}?g={older}", safe="")
    return f"{official_page(bwb, newer)}?VergelijkMet={compared}#{route.replace('/', '_')}"


def change_entry(newer: str, older: str, item: dict[str, str], change_type: str, subject: str, bwb: str) -> dict[str, str]:
    return {
        "effective_date": item["in_effect"], "published_date": "", "signed_date": "",
        "source": "Wetten.nl — officiële tekstvergelijking",
        "source_url": comparison_url(bwb, newer, older, item["route"]),
        # De versiedata dienen uitsluitend voor de reproduceerbare broncontrole.
        # Ze zijn geen juridische publicatie- of inwerkingtredingsdatum.
        "subject": subject, "change_type": change_type,
        "from_version": older, "to_version": newer,
    }


def records_for_backfill(regulation: dict, current_version: str, current_items: dict[str, dict[str, str]], snapshots: list[tuple[str, dict[str, dict[str, str]]]]) -> dict[str, dict]:
    records: dict[str, dict] = {}
    for item in current_items.values():
        versions = [(version, next((candidate for candidate in data.values() if candidate["label_id"] == item["label_id"]), None)) for version, data in snapshots]
        entries = []
        for (older, old_item), (newer, newer_item) in zip(versions, versions[1:]):
            if not old_item and newer_item:
                entries.append(change_entry(newer, older, newer_item, "ingevoerd", "Artikel ingevoerd", regulation["bwb"]))
            elif old_item and newer_item and old_item["fingerprint"] != newer_item["fingerprint"]:
                entries.append(change_entry(newer, older, newer_item, "gewijzigd", "Artikeltekst gewijzigd", regulation["bwb"]))
            elif old_item and newer_item and (old_item["number"] != newer_item["number"] or old_item["route"] != newer_item["route"]):
                entries.append(change_entry(newer, older, newer_item, "verplaatst", "Artikel verplaatst of hernummerd", regulation["bwb"]))
        records[f"{regulation['id']}:{item['number']}"] = {
            "regulation": regulation["id"], "article": item["number"],
            "official_url": official_page(regulation["bwb"], current_version, item["route"]),
            "verification": "official_text_comparison",
            "history_method": "official_regulation_version_snapshots",
            "modification_count": len(entries), "entries": entries,
        }
    return records


def snapshot_state(items: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    return {item["label_id"]: {key: item[key] for key in ("number", "route", "in_effect", "label_id", "fingerprint")} for item in items.values()}


def selected_items(regulation: dict, current_items: dict[str, dict[str, str]], paragraph: str | None) -> dict[str, dict[str, str]]:
    if not paragraph:
        return current_items
    graph = load_json(ROOT / "data" / "graph" / regulation["graph_file"], {})
    numbers = article_numbers_in_paragraph(graph, paragraph)
    missing = sorted(numbers - set(current_items))
    if missing:
        raise RuntimeError(f"{regulation['id']} § {paragraph}: artikelmetadata ontbreekt voor {', '.join(missing)}.")
    return {number: current_items[number] for number in numbers}


def pending_articles_not_in_official_snapshot(regulation: dict, current_items: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """Markeer aangekondigde artikelen zonder huidig Wetten.nl-artikelblok.

    Een dergelijke uitzondering is controleerbaar via de lokale, officiële
    regelingbron. Andere afwijkingen zijn altijd een buildfout: zo kan een
    parserprobleem niet ongemerkt als toekomstige regelgeving worden weggeschreven.
    """
    graph = load_json(ROOT / "data" / "graph" / regulation["graph_file"], {})
    graph_articles = {
        clean(str(node.get("number_display", node.get("number", "")))).lower()
        for node in graph.get("nodes", [])
        if str(node.get("type", "")).lower() == "article"
    }
    announced = not_yet_in_force_articles(ROOT / "data" / "source" / regulation["source_xml"])
    pending = {number: metadata for number, metadata in announced.items() if number not in current_items}
    unexplained = sorted(graph_articles - set(current_items) - set(pending))
    unexpected = sorted(set(current_items) - graph_articles)
    if unexplained or unexpected:
        details = []
        if unexplained:
            details.append("ontbrekende actuele artikelen: " + ", ".join(unexplained))
        if unexpected:
            details.append("artikelen buiten de juridische grafiek: " + ", ".join(unexpected))
        raise RuntimeError(f"{regulation['id']}: officiële artikeldekking is niet eenduidig ({'; '.join(details)}).")
    return pending


def pending_suffix(pending: dict[str, dict[str, str]]) -> str:
    count = len(pending)
    if not count:
        return ""
    noun = "aangekondigd artikel wacht" if count == 1 else "aangekondigde artikelen wachten"
    return f"; {count} {noun} nog op inwerkingtreding"


def load_payload(path: Path) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    data = load_json(path, {})
    records = data.get("articles") if isinstance(data.get("articles"), dict) else {}
    records = {key: value for key, value in records.items() if isinstance(value, dict) and value.get("verification") == "official_text_comparison"}
    return records, data.get("coverage") if isinstance(data.get("coverage"), dict) else {}, data.get("current_snapshots") if isinstance(data.get("current_snapshots"), dict) else {}


def full_backfill(regulation: dict, current_version: str, paragraph: str | None, cache_dir: Path) -> tuple[dict[str, dict], dict[str, dict], dict]:
    versions = official_versions(regulation, current_version)
    snapshots = [(version, regulation_snapshot(regulation, version, cache_dir)) for version in versions]
    current_items = selected_items(regulation, snapshots[-1][1], paragraph)
    pending = pending_articles_not_in_official_snapshot(regulation, snapshots[-1][1]) if paragraph is None else {}
    records = records_for_backfill(regulation, current_version, current_items, snapshots)
    complete = paragraph is None
    state = snapshot_state(snapshots[-1][1]) if complete else {}
    coverage = {"current_version": current_version, "article_count": len(current_items), "complete": complete, "history_versions": versions, "pending_articles": pending}
    suffix = pending_suffix(pending)
    print(f"{regulation['id']}: volledige officiële backfill met {len(versions)} regelingversies en {len(current_items)} actuele artikelen{suffix}.")
    return records, state, coverage


def incremental(regulation: dict, current_version: str, records: dict[str, dict], states: dict[str, dict], coverage: dict[str, dict], cache_dir: Path) -> tuple[dict[str, dict], dict[str, dict], dict]:
    old_state = states.get(regulation["id"], {})
    old_coverage = coverage.get(regulation["id"], {})
    if not old_coverage.get("complete") or not isinstance(old_state.get("articles"), dict):
        raise RuntimeError(f"{regulation['id']}: volledige basisvergelijking ontbreekt; voer eerst --full-backfill uit.")
    # Oudere opnames vervingen ook bron-ID's zoals _1 door /1. Herstel alleen
    # records waarvan de URL exact bij diezelfde bewaarde route en versie past.
    for item in old_state["articles"].values():
        if not isinstance(item, dict) or not isinstance(item.get("route"), str):
            continue
        old_route = item["route"]
        fixed_route = route_from_anchor(old_route.replace("/", "_"))
        if fixed_route == old_route:
            continue
        key = f"{regulation['id']}:{str(item.get('number', '')).lower()}"
        record = records.get(key)
        if not isinstance(record, dict) or record.get("official_url") != official_page(regulation["bwb"], old_coverage["current_version"], old_route):
            raise RuntimeError(f"{key}: eerdere officiële route kan niet veilig worden hersteld.")
        record["official_url"] = official_page(regulation["bwb"], old_coverage["current_version"], fixed_route)
        item["route"] = fixed_route
    if old_coverage.get("current_version") == current_version:
        stored_items = {
            str(item.get("number", "")).lower(): item
            for item in old_state["articles"].values()
            if isinstance(item, dict) and item.get("number")
        }
        pending = pending_articles_not_in_official_snapshot(regulation, stored_items)
        refreshed_coverage = dict(old_coverage)
        refreshed_coverage["pending_articles"] = pending
        refreshed_coverage["article_count"] = len(stored_items)
        suffix = pending_suffix(pending)
        print(f"{regulation['id']}: geen nieuwe officiële regelingversie; alleen de versiecatalogus en aangekondigde artikelen gecontroleerd, geen artikeltekst opgehaald{suffix}.")
        return records, old_state["articles"], refreshed_coverage
    current_items = regulation_snapshot(regulation, current_version, cache_dir)
    pending = pending_articles_not_in_official_snapshot(regulation, current_items)
    next_records = {key: value for key, value in records.items() if not key.startswith(regulation["id"] + ":")}
    for item in current_items.values():
        key = f"{regulation['id']}:{item['number']}"
        old_item = old_state["articles"].get(item["label_id"])
        old_key = f"{regulation['id']}:{old_item['number']}" if old_item else key
        record = dict(records.get(old_key, records.get(key, {})))
        entries = list(record.get("entries", []))
        if old_item is None:
            entries.append(change_entry(current_version, old_coverage["current_version"], item, "ingevoerd", "Artikel ingevoerd", regulation["bwb"]))
        elif old_item["fingerprint"] != item["fingerprint"]:
            entries.append(change_entry(current_version, old_coverage["current_version"], item, "gewijzigd", "Artikeltekst gewijzigd", regulation["bwb"]))
        elif old_item["number"] != item["number"] or old_item["route"] != item["route"]:
            entries.append(change_entry(current_version, old_coverage["current_version"], item, "verplaatst", "Artikel verplaatst of hernummerd", regulation["bwb"]))
        next_records[key] = {
            "regulation": regulation["id"], "article": item["number"],
            "official_url": official_page(regulation["bwb"], current_version, item["route"]),
            "verification": "official_text_comparison",
            "history_method": "official_regulation_version_snapshots",
            "modification_count": len(entries), "entries": entries,
        }
    new_coverage = {"current_version": current_version, "article_count": len(current_items), "complete": True, "history_versions": list(old_coverage.get("history_versions", [])) + [current_version], "pending_articles": pending}
    suffix = pending_suffix(pending)
    print(f"{regulation['id']}: incrementeel vergeleken met {old_coverage['current_version']}; één nieuwe regelingversie opgehaald{suffix}.")
    return next_records, snapshot_state(current_items), new_coverage


def write_payload(path: Path, records: dict[str, dict], coverage: dict[str, dict], states: dict[str, dict]) -> None:
    payload = {"schema_version": 3, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "coverage": coverage, "current_snapshots": states, "articles": dict(sorted(records.items()))}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--regulation", action="append", default=[], help="regeling-ID uit de catalogus; zonder optie alle regelingen")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--paragraph", help="huidige paragraaf, bijvoorbeeld 4.119")
    scope.add_argument("--all-current-articles", action="store_true", help="alle actuele artikelen binnen de gekozen regelingen")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--full-backfill", action="store_true", help="eenmalig alle officiële regelingversies vergelijken")
    mode.add_argument("--incremental", action="store_true", help="alleen nieuwe regelingversies vergelijken met de opgeslagen laatste opname")
    parser.add_argument("--expect-change", action="append", default=[])
    parser.add_argument("--write-history", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "article_history.json")
    parser.add_argument("--snapshot-cache-dir", type=Path, default=ROOT / "data" / "article_history_snapshots")
    args = parser.parse_args()
    if args.paragraph and len(args.regulation) != 1:
        parser.error("--paragraph vereist precies één --regulation.")
    if args.incremental and args.paragraph:
        parser.error("--incremental werkt alleen met --all-current-articles.")

    catalog = {item["id"]: item for item in load_regulations()}
    requested = [item.upper() for item in args.regulation] or list(catalog)
    if unknown := sorted(set(requested) - set(catalog)):
        parser.error("Onbekende regeling(en): " + ", ".join(unknown))
    versions = load_json(ROOT / "data" / "regulation_versions.json", {}).get("regulations", {})
    records, coverage, states = load_payload(args.output)
    expected = {str(article).lower() for article in args.expect_change}

    for regulation_id in requested:
        regulation = catalog[regulation_id]
        current_version = str(versions.get(regulation_id, {}).get("official_version_date", ""))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", current_version):
            raise RuntimeError(f"{regulation_id}: actuele officiële versiedatum ontbreekt.")
        if args.incremental:
            records, state, report = incremental(regulation, current_version, records, states, coverage, args.snapshot_cache_dir)
        else:
            scope_records, state, report = full_backfill(regulation, current_version, args.paragraph, args.snapshot_cache_dir)
            records.update(scope_records)
        coverage[regulation_id] = report
        if report.get("complete"):
            states[regulation_id] = {"version": current_version, "articles": state}

    missing_expected = sorted(article for article in expected if not any(key.endswith(":" + article) and value.get("modification_count") for key, value in records.items()))
    if missing_expected:
        raise RuntimeError("Verwachte inhoudelijke wijziging niet vastgesteld voor: " + ", ".join(missing_expected))
    if args.write_history:
        write_payload(args.output, records, coverage, states)
        print(f"Geverifieerde artikelhistorie geschreven: {len(records)} actuele artikelrecords.")
    print(f"Geslaagd: {sum(key.split(':', 1)[0] in requested for key in records)} artikelrecords in de gecontroleerde scope.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OfficialSourceUnavailable as error:
        print(f"OFFICIAL_SOURCE_UNAVAILABLE: {error}", file=sys.stderr)
        raise SystemExit(75) from error
