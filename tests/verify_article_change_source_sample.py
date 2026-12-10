#!/usr/bin/env python3
"""Strenge steekproef: lokale bronlaag versus de actuele Wetten.nl-tabel.

De selectie is bewust reproduceerbaar: voor elke catalogusregeling worden
maximaal twintig actuele artikelen gekozen met een vaste, regelinggebonden
seed. Daarmee blijft een afwijking reproduceerbaar en is de proef geen
toevallige geruststelling.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from build_article_change_sources import OfficialSourceUnavailable, overview_for_record
from regulation_catalog import load_regulations

SAMPLE_SIZE = 20


def sample_keys(keys: list[str], regulation: str) -> list[str]:
    rng = random.Random(f"owz-official-source-sample-v1:{regulation}")
    return sorted(rng.sample(sorted(keys), min(SAMPLE_SIZE, len(keys))))


def digest(entries: object) -> str:
    return hashlib.sha256(json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()[:12]


def cell(value: object) -> str:
    if isinstance(value, dict):
        label = str(value.get("label", ""))
        url = str(value.get("url", ""))
        return f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(label)}</a>' if url else html.escape(label or "—")
    return html.escape(str(value or "—"))


def table(entries: list[dict]) -> str:
    rows = "".join(
        "<tr>" + "".join(f"<td>{cell(entry.get(field))}</td>" for field in ("effective_date", "subject", "source_signed_date", "source_publication", "entry_signed_date", "entry_publication")) + "</tr>"
        for entry in entries
    ) or "<tr><td colspan='6'>Geen rijen</td></tr>"
    return "<table><thead><tr><th>Inwerkingtreding</th><th>Betreft</th><th>Ondertekening bron</th><th>Bekendmaking bron</th><th>Ondertekening inwerkingtreding</th><th>Bekendmaking inwerkingtreding</th></tr></thead><tbody>" + rows + "</tbody></table>"


def review_html(items: list[tuple[str, dict, list[dict], list[dict], bool]]) -> str:
    cards = "".join(
        f"<section class='card'><h2>{html.escape(key)}</h2><p class='{'ok' if ok else 'fail'}'>{'Gelijk' if ok else 'AFWIJKING'}</p><div class='comparison'><article><h3>Lokale appgegevens</h3>{table(local)}</article><article><h3>Actueel wetten.nl</h3>{table(official)}</article></div></section>"
        for key, _, local, official, ok in items
    )
    return """<!doctype html><html lang='nl'><meta charset='utf-8'><title>Steekproef artikelbronnen</title><style>body{font:15px Arial,sans-serif;background:#edf3f7;color:#182737;margin:0;padding:28px}main{max-width:1500px;margin:auto}h1{color:#124f76}.card{background:#fff;border:1px solid #cbd8e2;border-radius:8px;margin:18px 0;padding:16px}.card h2{margin:0}.ok{color:#176c42;font-weight:700}.fail{color:#a82c24;font-weight:700}.comparison{display:grid;grid-template-columns:1fr 1fr;gap:14px}article{min-width:0}h3{font-size:16px;color:#245b7e}table{border-collapse:collapse;width:100%;font-size:12px}th,td{border:1px solid #cbd8e2;padding:6px;vertical-align:top;text-align:left}th{background:#f0f6fa}a{color:#065fae}@media(max-width:900px){.comparison{grid-template-columns:1fr}}</style><main><h1>Steekproef officiële artikelbronnen</h1><p>Twintig reproduceerbaar gekozen artikelen per regeling. Links staat de lokale bronlaag die de app gebruikt; rechts staat de vers opgehaalde officiële tabel van wetten.nl. Een afwijking maakt de test ongeldig.</p>""" + cards + "</main></html>"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", type=Path, default=ROOT / "data" / "article_history.json")
    parser.add_argument("--sources", type=Path, default=ROOT / "data" / "article_change_sources.json")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--html-report", type=Path)
    args = parser.parse_args()
    history = json.loads(args.history.read_text(encoding="utf-8")).get("articles", {})
    sources = json.loads(args.sources.read_text(encoding="utf-8"))
    lines = ["# Steekproef officiële artikelbronnen", "", "Per regeling zijn maximaal twintig reproduceerbaar gekozen artikelen rechtstreeks vergeleken met hun actuele officiële wijzigingenoverzicht op wetten.nl.", "", "| Regeling | Artikel | Lokaal | Wetten.nl | Resultaat |", "|---|---|---|---|---|"]
    failures: list[str] = []
    review_items: list[tuple[str, dict, list[dict], list[dict], bool]] = []
    for regulation in load_regulations():
        reg_id = regulation["id"]
        keys = [key for key, record in history.items() if record.get("regulation") == reg_id and record.get("verification") == "official_text_comparison"]
        for key in sample_keys(keys, reg_id):
            record = history[key]
            local = sources.get("articles", {}).get(key)
            official = overview_for_record(record)
            local_entries = local.get("entries", []) if isinstance(local, dict) else []
            official_entries = official.get("entries", [])
            local_digest, official_digest = digest(local_entries), digest(official_entries)
            ok = local_entries == official_entries
            review_items.append((key, record, local_entries, official_entries, ok))
            lines.append(f"| {reg_id} | {record.get('article')} | `{local_digest}` | `{official_digest}` | {'gelijk' if ok else 'AFWIJKING'} |")
            if not ok:
                failures.append(key)
    report = "\n".join(lines) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    if args.html_report:
        args.html_report.parent.mkdir(parents=True, exist_ok=True)
        args.html_report.write_text(review_html(review_items), encoding="utf-8")
    print(report)
    if failures:
        raise RuntimeError("Lokale artikelbron wijkt af van wetten.nl: " + ", ".join(failures))
    print("Strenge bronsteekproef geslaagd.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OfficialSourceUnavailable as error:
        print(f"OFFICIAL_SOURCE_UNAVAILABLE: {error}", file=sys.stderr)
        raise SystemExit(75) from error
