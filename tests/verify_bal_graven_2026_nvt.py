#!/usr/bin/env python3
"""Regressiecontrole voor de NvT bij de actuele regels graven in bodem."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
notes = json.loads(
    (ROOT / 'data' / 'article_notes.json').read_text(encoding='utf-8')
)['regulations']['BAL']

SOURCE = 'Staatsblad 2026, 164'
EXPECTED = {
    '4.1219', '4.1220', '4.1221', '4.1222', '4.1223', '4.1224',
    '4.1225', '4.1226', '4.1227', '4.1228', '4.1229', '4.1230',
}

actual = {
    number for number, record in notes.items()
    if isinstance(record, dict)
    and any(note.get('source') == SOURCE for note in record.get('notes', []))
}
assert actual == EXPECTED, (
    'Stb. 2026, 164 moet uitsluitend aan de actuele artikelen van '
    f'paragraaf 4.119 zijn gekoppeld; gevonden: {sorted(actual)}.'
)

for number in sorted(EXPECTED):
    matches = [
        note for note in notes[number]['notes'] if note.get('source') == SOURCE
    ]
    assert len(matches) == 1, f'Artikel {number} heeft geen eenduidige 2026-NvT-koppeling.'
    note = matches[0]
    assert note.get('source_anchor') == 'd17e3849', f'Artikel {number} mist de officiële bronanker.'
    assert set(note.get('shared_for', [])) == EXPECTED - {number}, (
        f'Artikel {number} heeft een onjuiste groepsverwijzing.'
    )
    assert notes[number]['notes'][0].get('source') == SOURCE, (
        f'Artikel {number} toont niet eerst de actuele wijzigingsnota.'
    )

assert '4.1222a' not in actual, 'Vervallen artikel 4.1222a mag geen actuele NvT-koppeling krijgen.'
print('BAL graven in bodem gecontroleerd: actuele artikelen 4.1219 tot en met 4.1230.')
