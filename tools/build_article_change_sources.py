#!/usr/bin/env python3
"""Bouw een lokale, artikelgewijze kopie van het officiële wijzigingenoverzicht.

De bron is uitsluitend de tabel ``Wijzigingenoverzicht`` op wetten.nl.  De
tekstvergelijking in ``article_history.json`` bepaalt *welke* artikelen een
latere wijziging hebben; deze laag legt vervolgens vast welke Staatsblad- of
Staatscourantpublicatie daarbij hoort en welk inwerkingtredingsbesluit geldt.

Een bron wordt nooit op grond van alleen gelijke datums gekoppeld.  Voor elk
gewijzigd artikel wordt zijn eigen officiële informatietabel gelezen.  Voor
ongewijzigde artikelen wordt uitsluitend de oorspronkelijke regelingsbron
hergebruikt, nadat de artikelhistorie heeft vastgesteld dat het artikel vanaf
de eerste officiële versie ongewijzigd bestaat.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

try:
    # Alleen lokale Windows-werkplekken kunnen een aanvullende HTTPS-instelling
    # nodig hebben. GitHub Actions en de gepubliceerde bronlaag hebben deze
    # optionele hulp niet nodig en mogen er dus niet van afhangen.
    from network_environment import prepare_https_environment
except ModuleNotFoundError:
    def prepare_https_environment() -> None:
        return None

from regulation_catalog import load_regulations

WETTEN = "https://wetten.overheid.nl"
USER_AGENT = "Omgevingswet-Zoeker-article-source-audit/1.0"
DATE = re.compile(r"^\d{2}-\d{2}-\d{4}$")
# Wetten.nl is een publieke bron. De bronopbouw mag daarom nooit een burst van
# gelijktijdige artikelverzoeken veroorzaken. Ook bij twee workers start er
# hooguit één verzoek per halve seconde.
REQUEST_INTERVAL_SECONDS = 0.5
_REQUEST_LOCK = threading.Lock()
_NEXT_REQUEST_AT = 0.0


class OfficialSourceUnavailable(RuntimeError):
    """De officiële bron is tijdelijk niet bereikbaar; inhoud blijft intact."""


def clean(value: str) -> str:
    return " ".join(unescape(value).replace("\xa0", " ").split())


def iso_date(value: str) -> str:
    value = clean(value)
    if not DATE.fullmatch(value):
        return ""
    day, month, year = value.split("-")
    return f"{year}-{month}-{day}"


class ChangeOverviewParser(HTMLParser):
    """Lees tabellen met de wettelijke standaardkolommen zonder externe modules."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[dict[str, object]]]] = []
        self._table: list[list[dict[str, object]]] | None = None
        self._row: list[dict[str, object]] | None = None
        self._cell: dict[str, object] | None = None
        self._anchor: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "table" and self._table is None:
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in {"td", "th"} and self._row is not None:
            self._cell = {"text": [], "links": []}
        elif tag == "a" and self._cell is not None:
            self._anchor = {"href": attributes.get("href") or "", "text": ""}
        elif tag == "br" and self._cell is not None:
            self._cell["text"].append(" ")

    def handle_data(self, value: str) -> None:
        if self._cell is not None:
            self._cell["text"].append(value)
        if self._anchor is not None:
            self._anchor["text"] += value

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None and self._cell is not None:
            if self._anchor["href"]:
                self._cell["links"].append(dict(self._anchor))
            self._anchor = None
        elif tag in {"td", "th"} and self._cell is not None and self._row is not None:
            self._cell["text"] = clean("".join(self._cell["text"]))
            self._row.append(self._cell)
            self._cell = None
        elif tag == "tr" and self._row is not None and self._table is not None:
            self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None


def publication(cell: dict[str, object]) -> dict[str, str]:
    links = cell.get("links", [])
    link = links[0] if isinstance(links, list) and links else {}
    return {
        "label": clean(str(cell.get("text", ""))),
        "url": urljoin(WETTEN, str(link.get("href", ""))) if isinstance(link, dict) and link.get("href") else "",
    }


def subject_value(cell: dict[str, object]) -> str:
    """Lees het juridische type zonder de toelichtende regelingslijst erachter."""
    links = cell.get("links", [])
    if isinstance(links, list) and links:
        first = clean(str(links[0].get("text", "")))
        if first:
            return first
    return clean(re.split(r"\s+(?:Datum van inwerkingtreding|Ontstaansbron|Inwerkingtredingsbron):", str(cell.get("text", "")), maxsplit=1)[0])


def parse_change_overview(html: str) -> list[dict[str, object]]:
    """Geef exact de rijen uit de officiële artikelwijzigingstabel terug."""
    parser = ChangeOverviewParser()
    parser.feed(html)
    parser.close()
    for table in parser.tables:
        text = " ".join(str(cell.get("text", "")) for row in table for cell in row[:9])
        if not {"Ontstaansbron", "Inwerkingtreding", "Datum van inwerkingtreding"}.issubset(set(re.findall(r"Ontstaansbron|Inwerkingtreding|Datum van inwerkingtreding", text))):
            continue
        rows: list[dict[str, object]] = []
        for cells in table:
            # Artikelpagina's hebben een kolom ``Opmerking``; de regelingbrede
            # tabel niet. De eerste acht juridische velden zijn identiek.
            if len(cells) not in {8, 9}:
                continue
            subject = subject_value(cells[2])
            source = publication(cells[4])
            entry = publication(cells[7])
            # Wetten.nl gebruikt naast ``Nieuwe-regeling`` en ``Wijziging``
            # bijvoorbeeld ook ``Nieuw`` en ``Vervallen``. De kolomkoppen zijn
            # de betrouwbare structuur; het juridische type mag dus niet
            # kunstmatig worden beperkt tot twee woorden.
            if not subject or subject in {"Betreft", "Nieuwe-regeling / Wijziging"} or not (source["label"] or entry["label"]):
                continue
            rows.append({
                "effective_date": iso_date(str(cells[0].get("text", ""))),
                "retroactive_date": iso_date(str(cells[1].get("text", ""))),
                "subject": subject,
                "source_signed_date": iso_date(str(cells[3].get("text", ""))),
                "source_publication": source,
                "parliamentary_documents": publication(cells[5]),
                "entry_signed_date": iso_date(str(cells[6].get("text", ""))),
                "entry_publication": entry,
                "note": clean(str(cells[8].get("text", ""))) if len(cells) == 9 else "",
            })
        if rows:
            return rows
    raise RuntimeError("Officiële wijzigingstabel ontbreekt of heeft een onbekende kolomindeling.")


def information_url(official_url: str) -> str:
    return official_url.rstrip("/") + "/informatie"


def overview_url(official_url: str) -> str:
    return information_url(official_url) + "#tab-wijzigingenoverzicht"


def fetch(url: str) -> str:
    prepare_https_environment()
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    unavailable: Exception | None = None
    for attempt in range(4):
        try:
            global _NEXT_REQUEST_AT
            with _REQUEST_LOCK:
                now = time.monotonic()
                pause = max(0.0, _NEXT_REQUEST_AT - now)
                _NEXT_REQUEST_AT = max(now, _NEXT_REQUEST_AT) + REQUEST_INTERVAL_SECONDS
            if pause:
                time.sleep(pause)
            with urlopen(request, timeout=60) as response:  # nosec B310: vaste officiële host
                return response.read().decode("utf-8", "replace")
        except HTTPError as error:
            # 403 is bij deze publieke bron in de praktijk een tijdelijke
            # rate-limit/WAF-reactie. Een inhoudelijke bronfout blijft een fout.
            if error.code not in {403, 408, 429, 500, 502, 503, 504}:
                raise
            unavailable = error
        except URLError as error:
            unavailable = error
        if attempt < 3:
            time.sleep(2 ** (attempt + 1))
    raise OfficialSourceUnavailable(f"{url}: {unavailable}")


def overview_for_record(record: dict[str, object]) -> dict[str, object]:
    official_url = str(record.get("official_url", ""))
    if not official_url.startswith(WETTEN + "/"):
        raise RuntimeError("Artikelrecord heeft geen officiële Wetten.nl-route.")
    return {
        "official_url": official_url,
        "overview_url": overview_url(official_url),
        "entries": parse_change_overview(fetch(information_url(official_url))),
        "verification": "official_article_change_overview",
    }


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    return value if isinstance(value, dict) else {}


def record_digest(record: dict[str, object]) -> str:
    payload = {
        "official_url": record.get("official_url", ""),
        "entries": record.get("entries", []),
        "modification_count": record.get("modification_count", 0),
    }
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def publication_digest(entries: object) -> str:
    """Vingerafdruk van officiële publicaties, ook wanneer zij nog toekomstig zijn."""
    return hashlib.sha256(json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", type=Path, default=ROOT / "data" / "article_history.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "article_change_sources.json")
    parser.add_argument("--regulation", action="append", default=[])
    parser.add_argument("--workers", type=int, default=2, help="maximaal aantal gelijktijdige officiële bronverzoeken (standaard 2)")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    history = load_json(args.history)
    records = history.get("articles") if isinstance(history.get("articles"), dict) else {}
    records = {
        key: value for key, value in records.items()
        if isinstance(value, dict) and value.get("verification") == "official_text_comparison"
    }
    catalog = {item["id"]: item for item in load_regulations()}
    requested = [value.upper() for value in args.regulation] or list(catalog)
    if unknown := sorted(set(requested) - set(catalog)):
        parser.error("Onbekende regeling(en): " + ", ".join(unknown))
    if not 1 <= args.workers <= 8:
        parser.error("--workers moet tussen 1 en 8 liggen.")

    existing = load_json(args.output)
    source_articles = existing.get("articles") if isinstance(existing.get("articles"), dict) else {}
    coverage = existing.get("coverage") if isinstance(existing.get("coverage"), dict) else {}
    publication_history = load_json(ROOT / "data" / "regulation_publication_history.json").get("entries", {})

    for regulation in requested:
        current = [(key, record) for key, record in records.items() if record.get("regulation") == regulation]
        current_publication_digest = publication_digest(publication_history.get(regulation, []))
        previous_report = coverage.get(regulation, {})
        refresh_for_publication = bool(previous_report.get("publication_digest")) and previous_report.get("publication_digest") != current_publication_digest
        if refresh_for_publication:
            print(f"{regulation}: nieuwe officiële regelingpublicatie vastgesteld; alle artikeloverzichten worden vernieuwd.", flush=True)
        for stale_key in [key for key in source_articles if key.startswith(regulation + ":") and key not in dict(current)]:
            source_articles.pop(stale_key, None)
        pending: list[tuple[str, dict, str]] = []
        for key, record in sorted(current):
            digest = record_digest(record)
            cached = source_articles.get(key)
            if not refresh_for_publication and isinstance(cached, dict) and cached.get("history_digest") == digest and cached.get("verification") == "official_article_change_overview":
                continue
            pending.append((key, record, digest))
        if pending:
            print(f"{regulation}: {len(pending)} van {len(current)} officiële artikelbronnen worden gecontroleerd.", flush=True)
            with ThreadPoolExecutor(max_workers=args.workers) as executor:
                futures = {executor.submit(overview_for_record, record): (key, record, digest) for key, record, digest in pending}
                for position, future in enumerate(as_completed(futures), start=1):
                    key, record, digest = futures[future]
                    try:
                        overview = future.result()
                    except RuntimeError as error:
                        raise RuntimeError(f"{regulation} {key}: officiële artikelbron niet leesbaar: {error}") from error
                    overview.update({"history_digest": digest, "regulation": regulation, "article": record.get("article", "")})
                    source_articles[key] = overview
                    if position == len(pending) or position % 25 == 0:
                        print(f"{regulation}: {position}/{len(pending)} officiële artikelbronnen gecontroleerd.", flush=True)

        exact_count = sum(1 for key, _ in current if isinstance(source_articles.get(key), dict) and source_articles[key].get("verification") == "official_article_change_overview")
        coverage[regulation] = {
            "complete": exact_count == len(current),
            "article_count": len(current),
            "exact_article_count": exact_count,
            "publication_digest": current_publication_digest,
        }
        if args.write:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            partial = {"schema_version": 1, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "coverage": dict(sorted(coverage.items())), "articles": dict(sorted(source_articles.items()))}
            args.output.write_text(json.dumps(partial, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{regulation}: {exact_count}/{len(current)} artikelen met een exacte officiële wijzigingstabel.")

    payload = {
        "schema_version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "coverage": dict(sorted(coverage.items())),
        "articles": dict(sorted(source_articles.items())),
    }
    incomplete = [reg for reg in requested if not coverage.get(reg, {}).get("complete")]
    if incomplete:
        raise RuntimeError("Onvolledige officiële bronlaag: " + ", ".join(incomplete))
    if args.write:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"Officiële artikelbronnen geschreven: {len(source_articles)} exacte artikeloverzichten.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OfficialSourceUnavailable as error:
        print(f"OFFICIAL_SOURCE_UNAVAILABLE: {error}", file=sys.stderr)
        raise SystemExit(75) from error
