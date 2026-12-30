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
import os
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
_METRICS_LOCK = threading.Lock()
_METRICS = {"attempts": 0, "success": 0, "failures": 0, "seconds": 0.0}


def metrics_text() -> str:
    with _METRICS_LOCK:
        values = dict(_METRICS)
    mean = values["seconds"] / values["attempts"] if values["attempts"] else 0
    return (f"Bronmetingen: {values['attempts']} verzoeken, {values['success']} geslaagd, "
            f"{values['failures']} mislukt, gemiddelde verzoekduur {mean:.2f} s.")


def save_checkpoint(path: Path, entries: dict, failures: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps({"schema_version": 1, "articles": entries, "consecutive_source_failures": failures}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    os.replace(temporary, path)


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


def document_identity(value: object) -> str:
    """Geef de juridische identiteit van een bekendmaking, nooit de opmaak."""
    if not isinstance(value, dict):
        return ""
    url = clean(str(value.get("url", "")))
    label = clean(str(value.get("label", "")))
    return url or label


def entry_moment(row: dict[str, object]) -> bool:
    """Een bronregel zonder inwerkingtredingsgegevens is slechts context."""
    return any((
        clean(str(row.get("effective_date", ""))),
        clean(str(row.get("retroactive_date", ""))),
        clean(str(row.get("entry_signed_date", ""))),
        document_identity(row.get("entry_publication")),
        clean(str(row.get("note", ""))),
    ))


def source_identity(row: dict[str, object]) -> tuple[str, str, str]:
    """Eén juridische ontstaansbron, onafhankelijk van lege uitvoeringscellen."""
    return (
        clean(str(row.get("subject", ""))),
        document_identity(row.get("source_publication")),
        document_identity(row.get("parliamentary_documents")),
    )


def event_identity(row: dict[str, object]) -> tuple[str, str, str, str, str]:
    """Eén inwerkingtredingsmoment binnen een unieke ontstaansbron."""
    return source_identity(row) + (
        document_identity(row.get("entry_publication")),
        clean(str(row.get("effective_date", ""))) or clean(str(row.get("retroactive_date", ""))),
    )


def populated(value: object) -> bool:
    return bool(document_identity(value)) if isinstance(value, dict) else bool(clean(str(value or "")))


def combine_event_rows(base: dict[str, object], candidate: dict[str, object]) -> dict[str, object]:
    """Vul één juridische gebeurtenis aan; tegenstrijdige brongegevens falen."""
    result = dict(base)
    fields = (
        "effective_date", "retroactive_date", "source_signed_date", "source_publication",
        "parliamentary_documents", "entry_signed_date", "entry_publication", "note",
    )
    for field in fields:
        existing, incoming = result.get(field), candidate.get(field)
        if not populated(existing):
            result[field] = incoming
        elif populated(incoming) and existing != incoming:
            raise RuntimeError(
                "Tegenstrijdige officiële gegevens voor één juridische brongebeurtenis: "
                f"{field} ({existing!r} tegenover {incoming!r})."
            )
    return result


def canonical_change_events(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """Zet fysieke tabelrijen om naar unieke juridische brongebeurtenissen.

    Wetten.nl kan een bronregel zonder uitvoeringsgegevens tonen naast dezelfde
    bronregel mét inwerkingtreding. De eerste is geen zelfstandig juridisch
    moment. Deze normalisatie gebeurt bij de bronopbouw, nooit in de interface.
    """
    grouped: dict[tuple[str, str, str], list[dict[str, object]]] = {}
    order: list[tuple[str, str, str]] = []
    for row in rows:
        key = source_identity(row)
        if key not in grouped:
            grouped[key] = []
            order.append(key)
        grouped[key].append(row)

    canonical: list[dict[str, object]] = []
    for key in order:
        source_rows = grouped[key]
        moments = [row for row in source_rows if entry_moment(row)]
        candidates = moments or source_rows[:1]
        by_event: dict[tuple[str, str, str, str, str], dict[str, object]] = {}
        event_order: list[tuple[str, str, str, str, str]] = []
        for row in candidates:
            event_key = event_identity(row) if entry_moment(row) else key + ("", "")
            if event_key not in by_event:
                by_event[event_key] = dict(row)
                event_order.append(event_key)
            else:
                by_event[event_key] = combine_event_rows(by_event[event_key], row)
        canonical.extend(by_event[event_key] for event_key in event_order)
    return canonical


def parse_change_overview(html: str) -> list[dict[str, object]]:
    """Lees de officiële tabel als unieke juridische brongebeurtenissen."""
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
            return canonical_change_events(rows)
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
        started = None
        success = False
        try:
            global _NEXT_REQUEST_AT
            with _REQUEST_LOCK:
                now = time.monotonic()
                pause = max(0.0, _NEXT_REQUEST_AT - now)
                _NEXT_REQUEST_AT = max(now, _NEXT_REQUEST_AT) + REQUEST_INTERVAL_SECONDS
            if pause:
                time.sleep(pause)
            started = time.monotonic()
            with urlopen(request, timeout=60) as response:  # nosec B310: vaste officiële host
                body = response.read().decode("utf-8", "replace")
            success = True
            return body
        except HTTPError as error:
            # 403 is bij deze publieke bron in de praktijk een tijdelijke
            # rate-limit/WAF-reactie. Een inhoudelijke bronfout blijft een fout.
            if error.code not in {403, 408, 429, 500, 502, 503, 504}:
                raise
            unavailable = error
        except (URLError, TimeoutError) as error:
            unavailable = error
        finally:
            if started is not None:
                with _METRICS_LOCK:
                    _METRICS['attempts'] += 1
                    _METRICS['success' if success else 'failures'] += 1
                    _METRICS['seconds'] += time.monotonic() - started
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


def migrate_cached_events(source_articles: dict[str, object]) -> int:
    """Normaliseer bestaande cachegegevens zonder alle officiële pagina's opnieuw op te halen."""
    migrated = 0
    for record in source_articles.values():
        if not isinstance(record, dict) or not isinstance(record.get("entries"), list):
            continue
        normalized = canonical_change_events(record["entries"])
        if normalized != record["entries"]:
            record["entries"] = normalized
            migrated += 1
    return migrated


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", type=Path, default=ROOT / "data" / "article_history.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "article_change_sources.json")
    parser.add_argument("--regulation", action="append", default=[])
    parser.add_argument("--workers", type=int, default=2, help="maximaal aantal gelijktijdige officiële bronverzoeken (standaard 2)")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--checkpoint", type=Path, help="Afzonderlijke hervatbare controlevoortgang, niet voor publicatie")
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
    migrated = migrate_cached_events(source_articles)
    if migrated:
        print(f"{migrated} bestaande artikeloverzichten zijn naar unieke juridische brongebeurtenissen omgezet.", flush=True)
    publication_history = load_json(ROOT / "data" / "regulation_publication_history.json").get("entries", {})
    checkpoint_data = load_json(args.checkpoint) if args.checkpoint else {}
    checkpoints = checkpoint_data.get('articles', {}) if checkpoint_data.get('schema_version') == 1 else {}
    if not isinstance(checkpoints, dict):
        checkpoints = {}
    prior_failures = checkpoint_data.get('consecutive_source_failures', 0)
    if not isinstance(prior_failures, int) or prior_failures < 0:
        prior_failures = 0
    new_results = 0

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
            resumed = checkpoints.get(key)
            if (isinstance(resumed, dict) and resumed.get('publication_digest') == current_publication_digest
                    and resumed.get('history_digest') == digest
                    and resumed.get('official_url') == record.get('official_url')
                    and resumed.get('verification') == 'official_article_change_overview'
                    and isinstance(resumed.get('entries'), list) and resumed['entries']
                    and resumed['entries'] == canonical_change_events(resumed['entries'])):
                source_articles[key] = resumed
                continue
            if not refresh_for_publication and isinstance(cached, dict) and cached.get("history_digest") == digest and cached.get("verification") == "official_article_change_overview":
                continue
            pending.append((key, record, digest))
        if pending:
            print(f"{regulation}: {len(pending)} van {len(current)} officiële artikelbronnen worden gecontroleerd.", flush=True)
            executor = ThreadPoolExecutor(max_workers=args.workers)
            try:
                futures = {executor.submit(overview_for_record, record): (key, record, digest) for key, record, digest in pending}
                for position, future in enumerate(as_completed(futures), start=1):
                    key, record, digest = futures[future]
                    try:
                        overview = future.result()
                    except OfficialSourceUnavailable as error:
                        raise OfficialSourceUnavailable(f"{regulation} {key}: officiële artikelbron niet leesbaar: {error}") from error
                    except RuntimeError as error:
                        raise RuntimeError(f"{regulation} {key}: officiële artikelbron niet leesbaar: {error}") from error
                    overview.update({"history_digest": digest, "regulation": regulation, "article": record.get("article", "")})
                    source_articles[key] = overview
                    checkpoints[key] = {**overview, 'publication_digest': current_publication_digest}
                    new_results += 1
                    if position == len(pending) or position % 25 == 0:
                        if args.checkpoint:
                            save_checkpoint(args.checkpoint, checkpoints, prior_failures)
                        print(f"{regulation}: {position}/{len(pending)} officiële artikelbronnen gecontroleerd.", flush=True)
                        print(metrics_text(), flush=True)
            except OfficialSourceUnavailable:
                prior_failures = 1 if new_results else prior_failures + 1
                print(f"Hervatting: {new_results} nieuwe artikelbronnen opgeslagen; opeenvolgende bronfouten sinds voortgang: {prior_failures}.", flush=True)
                raise
            finally:
                executor.shutdown(wait=True, cancel_futures=True)
                if args.checkpoint:
                    save_checkpoint(args.checkpoint, checkpoints, prior_failures)
                print(metrics_text(), flush=True)

        exact_count = sum(1 for key, _ in current if isinstance(source_articles.get(key), dict) and source_articles[key].get("verification") == "official_article_change_overview")
        coverage[regulation] = {
            "complete": exact_count == len(current),
            "article_count": len(current),
            "exact_article_count": exact_count,
            "publication_digest": current_publication_digest,
        }
        if args.write:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            partial = {"schema_version": 2, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "coverage": dict(sorted(coverage.items())), "articles": dict(sorted(source_articles.items()))}
            args.output.write_text(json.dumps(partial, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{regulation}: {exact_count}/{len(current)} artikelen met een exacte officiële wijzigingstabel.")

    payload = {
        "schema_version": 2,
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
    if args.checkpoint:
        failures = prior_failures if os.environ.get('OWZ_HISTORY_SOURCE_UNAVAILABLE') == 'true' and not new_results else 0
        save_checkpoint(args.checkpoint, checkpoints, failures)
        if failures:
            print(f'Artikelbronnen voltooid; eerdere bronfoutteller blijft {failures} omdat de artikelhistorie nog onbereikbaar is.', flush=True)
        else:
            print('Broncontrole voltooid; teller voor bronuitval teruggezet.', flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OfficialSourceUnavailable as error:
        print(f"OFFICIAL_SOURCE_UNAVAILABLE: {error}", file=sys.stderr)
        raise SystemExit(75) from error
