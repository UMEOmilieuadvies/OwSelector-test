#!/usr/bin/env python3
"""Bouw brongebonden NvT-koppelingen voor alle huidige kernregelingen.

Een wijzigingsnota wordt alleen gepubliceerd als de catalogus de officiële bron,
een unieke herkenningspassage en een expliciete juridische scope bevat. Zo kan
een bron nooit alleen op grond van trefwoorden aan artikelen verschijnen.
"""
from __future__ import annotations

from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "nvt_catalog.json"
NVT = ROOT / "data" / "nvt"
SOURCE = ROOT / "data" / "source"
ARTICLE = re.compile(r"\bartik(?:el|elen)\s+(\d+(?:\.\d+)+[a-z]?)\b", re.I)
PARAGRAPH = re.compile(r"(?:§|paragraaf)\s*(\d+(?:\.\d+)+[a-z]?)\b", re.I)
SPACE = re.compile(r"\s+")


def clean(value):
    return SPACE.sub(" ", value).strip()


def local(element):
    return element.tag.rsplit("}", 1)[-1]


def current_articles(regulation, source_file):
    """Geef uitsluitend actuele BWB-artikelen en hun paragraaf terug."""
    source = SOURCE / source_file
    if not source.exists():
        raise RuntimeError(f"{regulation}: actuele officiële regeling ontbreekt: {source}")
    numbers, by_paragraph = set(), defaultdict(set)
    paragraph = ""
    for element in ET.parse(source).getroot().iter():
        if local(element) == "paragraaf":
            paragraph = element.attrib.get("label", "").replace("§ ", "").strip()
        elif local(element) == "artikel":
            if element.attrib.get("status") == "vervallen":
                continue
            number = element.attrib.get("label", "").removeprefix("Artikel ").strip()
            if number:
                numbers.add(number)
                if paragraph:
                    by_paragraph[paragraph].add(number)
    return numbers, by_paragraph


class Sections(HTMLParser):
    """Lees kop, bronanker en tekst van officiële NvT-passage."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.started = False
        self.heading = ""
        self.anchor = ""
        self.heading_parts = None
        self.parts = []
        self.sections = []

    def handle_starttag(self, tag, attrs):
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.flush()
            self.heading_parts, self.anchor = [], ""
        elif self.heading_parts is not None and tag == "a":
            self.anchor = dict(attrs).get("id", "") or self.anchor
        elif self.started and tag in {"p", "li"}:
            self.parts.append("\n")

    def handle_data(self, value):
        value = clean(value)
        if not value:
            return
        if self.heading_parts is not None:
            self.heading_parts.append(value)
        elif self.started:
            self.parts.append(value)

    def handle_endtag(self, tag):
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"} and self.heading_parts is not None:
            heading = clean(" ".join(self.heading_parts))
            self.heading_parts = None
            if not self.started:
                if heading.lower() == "toelichting" or "nota van toelichting" in heading.lower():
                    self.started = True
                return
            self.heading = heading
        elif self.started and tag in {"p", "li"}:
            self.parts.append("\n")

    def flush(self):
        text = clean(" ".join(self.parts))
        if self.heading and text:
            self.sections.append({"heading": self.heading, "text": text, "anchor": self.anchor})
        self.heading, self.anchor, self.parts = "", "", []

    def result(self):
        self.flush()
        return self.sections


def source_note(document, section, targets, article):
    url = document["url"] + (f"#{section['anchor']}" if section["anchor"] else "")
    return {
        "source": document["publication"],
        "url": url,
        "source_anchor": section["anchor"],
        "source_location_status": "exact" if section["anchor"] else "publication",
        "source_headings": [section["heading"]],
        "text": section["heading"] + "\n" + section["text"],
        "shared_for": sorted(targets - {article}),
        "source_kind": "wijzigingsnota",
    }


def required_section(sections, document):
    marker = document["verification"].get("contains", "")
    matches = [item for item in sections if marker and marker in item["text"]]
    if len(matches) != 1:
        raise RuntimeError(
            f"{document['file']}: verplichte NvT-passage is niet uniek gevonden ({len(matches)} treffers)."
        )
    return matches[0]


def scoped_targets(document, numbers, by_paragraph):
    check = document["verification"]
    articles = set(check.get("target_articles", []))
    paragraphs = check.get("target_paragraphs", [])
    if articles and paragraphs:
        raise RuntimeError(f"{document['file']}: artikel- en paragraafscope mogen niet worden gemengd.")
    if articles:
        missing = articles - numbers
        if missing:
            raise RuntimeError(f"{document['file']}: niet-actuele doelartikelen: {sorted(missing)}.")
        return articles
    if paragraphs:
        targets = set().union(*(by_paragraph.get(number, set()) for number in paragraphs))
        if targets:
            return targets
    raise RuntimeError(f"{document['file']}: expliciete scope zonder actuele artikelen.")


def link_scoped(linked, document, sections, numbers, by_paragraph):
    targets = scoped_targets(document, numbers, by_paragraph)
    section = required_section(sections, document)
    for article in sorted(targets):
        linked[article].append(source_note(document, section, targets, article))


def link_juridical_headings(linked, document, sections, numbers, by_paragraph):
    """Compatibiliteitsmodus voor een reeds gecontroleerde, artikelsgewijze bron."""
    implied_article = ""
    for section in sections:
        heading = section["heading"]
        direct = set(ARTICLE.findall(heading)) & numbers
        paragraphs = set(PARAGRAPH.findall(heading)) & set(by_paragraph)
        if direct:
            implied_article = sorted(direct)[0]
        elif paragraphs and heading.lstrip().startswith("§"):
            implied_article = sorted(by_paragraph[sorted(paragraphs)[0]])[0]
        elif re.match(r"^(eerste|tweede|derde|vierde|vijfde|zesde) lid\b", heading, re.I) and implied_article:
            direct = {implied_article}
        targets = direct | set().union(*(by_paragraph[item] for item in paragraphs)) if paragraphs else direct
        for article in sorted(targets):
            linked[article].append(source_note(document, section, targets, article))


def build_regulation(regulation, documents, source_file):
    numbers, by_paragraph = current_articles(regulation, source_file)
    linked = defaultdict(list)
    for document in documents:
        path = NVT / document["file"]
        if not path.exists():
            raise RuntimeError(f"{regulation}: officiële wijzigingsbron ontbreekt: {path}")
        parser = Sections()
        parser.feed(path.read_text(encoding="utf-8", errors="replace"))
        sections = parser.result()
        mode = document["verification"].get("mode", "scoped")
        if mode == "scoped":
            link_scoped(linked, document, sections, numbers, by_paragraph)
        elif mode == "juridical_heading":
            link_juridical_headings(linked, document, sections, numbers, by_paragraph)
        else:
            raise RuntimeError(f"{document['file']}: onbekende verificatiemodus {mode!r}.")
        article = document["verification"].get("article")
        if article not in linked:
            raise RuntimeError(f"{document['file']}: verplichte proefkoppeling artikel {article} ontbreekt.")

    output = ROOT / "data" / f"article_notes_{regulation.lower()}_amendments.json"
    output.write_text(
        json.dumps({"schema": 2, "regulation": regulation, "sources": documents, "articles": dict(linked)}, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[{regulation}] {len(linked)} artikelen uit {len(documents)} gecontroleerde wijzigingsbron(nen)")


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    expected_outputs = set()
    regulation_sources = {}
    for regulation in catalog["regulations"]:
        code = regulation.get("id", "")
        source_file = regulation.get("source_xml", "")
        if not code or code in regulation_sources:
            raise RuntimeError("NvT-catalogus bevat een ontbrekende of dubbele regelingcode.")
        if not source_file or source_file in regulation_sources.values():
            raise RuntimeError(f"{code}: bron-XML ontbreekt of is dubbel.")
        regulation_sources[code] = source_file
        documents = [item for item in regulation.get("documents", []) if item.get("kind") == "amendment"]
        if documents:
            expected_outputs.add(f"article_notes_{code.lower()}_amendments.json")
            build_regulation(code, documents, source_file)
    actual_outputs = {path.name for path in (ROOT / "data").glob("article_notes_*_amendments.json")}
    unexpected = actual_outputs - expected_outputs
    if unexpected:
        raise RuntimeError(f"Niet-geregistreerde wijzigingsbronbestanden: {sorted(unexpected)}")
    print("Wijzigings-NvT-koppelingen gebouwd voor alle geregistreerde bronnen.")


if __name__ == "__main__":
    main()
