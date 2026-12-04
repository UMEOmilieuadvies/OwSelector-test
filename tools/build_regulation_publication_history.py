#!/usr/bin/env python3
"""Bouw een controleerbare regelingbrede publicatiehistorie uit wetten.nl.

De eerste vulling vormt uitsluitend de historie. Pas bij een latere, volledig
geslaagde bronvergelijking worden onbekende officiële records als nieuw gemeld.
Zo veroorzaakt een eerste publicatie nooit een onterechte startmelding.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

from build_article_history import fetch, parse_history

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "regulation_publication_history.json"
START = "2024-01-01"
REGULATIONS = {
    "OW": ("Omgevingswet", "BWBR0037885"),
    "BAL": ("Besluit activiteiten leefomgeving (BAL)", "BWBR0041330"),
    "BBL": ("Besluit bouwwerken leefomgeving (BBL)", "BWBR0041297"),
    "BKL": ("Besluit kwaliteit leefomgeving (BKL)", "BWBR0041313"),
    "OB": ("Omgevingsbesluit (OB)", "BWBR0041278"),
    "OR": ("Omgevingsregeling (OR)", "BWBR0045528"),
    "IWO": ("Invoeringswet Omgevingswet", "BWBR0043660"),
}


def clean(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def summary(regulation: str, subject: str) -> str:
    value = clean(f"Officiële wijziging van {regulation}. {subject}")
    return value[:147].rstrip() + ("…" if len(value) > 147 else "")


def record_key(item: dict[str, str]) -> str:
    return "|".join(clean(item.get(name, "")).lower() for name in ("effective_date", "published_date", "subject", "source"))


def load_previous() -> dict:
    try:
        return json.loads(OUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main() -> None:
    previous = load_previous()
    previous_entries = previous.get("entries", {}) if isinstance(previous.get("entries"), dict) else {}
    initialized = bool(previous.get("initialized"))
    entries: dict[str, list[dict[str, str]]] = {}
    new_entries: list[dict[str, str]] = []
    failures: list[str] = []

    for reg_id, (name, bwb) in REGULATIONS.items():
        url = f"https://wetten.overheid.nl/{bwb}/informatie"
        try:
            rows = parse_history(fetch(url), url)
        except Exception as error:  # Keep the prior verified cache on a temporary source failure.
            failures.append(f"{reg_id}: {error}")
            entries[reg_id] = previous_entries.get(reg_id, [])
            continue
        records = []
        old_keys = {record_key(item) for item in previous_entries.get(reg_id, []) if isinstance(item, dict)}
        for row in rows:
            effective = clean(row.get("effective_date"))
            published = clean(row.get("published_date"))
            if max(effective or "0000-00-00", published or "0000-00-00") < START:
                continue
            item = {
                "id": "", "regulation": reg_id, "regulation_name": name,
                "subject": clean(row.get("subject")) or "Officiële wijziging",
                "summary": summary(name, clean(row.get("subject"))),
                "published_date": published, "effective_date": effective,
                "source": clean(row.get("source")) or "Officiële bekendmaking",
                "source_url": urljoin(url, clean(row.get("source_url"))),
            }
            item["id"] = record_key(item)
            records.append(item)
            if initialized and item["id"] not in old_keys:
                new_entries.append(item)
        entries[reg_id] = sorted({item["id"]: item for item in records}.values(), key=lambda item: (item["effective_date"], item["published_date"], item["id"]), reverse=True)

    if failures and not initialized:
        raise RuntimeError("Eerste historische vulling onvolledig: " + " | ".join(failures))
    payload = {
        "schema_version": 1, "initialized": initialized or not failures,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "history_start": START, "entries": entries,
        "new_entries": [] if not initialized else new_entries,
        "source_failures": failures,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Regelinghistorie: {sum(map(len, entries.values()))} records; {len(new_entries)} nieuw; {len(failures)} bronfouten.")


if __name__ == "__main__":
    main()
