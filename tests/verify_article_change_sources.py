#!/usr/bin/env python3
"""Contracttest voor de lokale kopie van het Wetten.nl-wijzigingenoverzicht."""
from __future__ import annotations

import importlib.util
import builtins
from pathlib import Path
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("article_change_sources", ROOT / "tools" / "build_article_change_sources.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

# De bronopbouwer mag in GitHub Actions niet afhangen van een uitsluitend
# lokaal Windows-hulpbestand.
original_import = builtins.__import__
def without_local_network_helper(name, *args, **kwargs):
    if name == "network_environment":
        raise ModuleNotFoundError(name)
    return original_import(name, *args, **kwargs)

try:
    builtins.__import__ = without_local_network_helper
    fallback_spec = importlib.util.spec_from_file_location("article_change_sources_without_helper", ROOT / "tools" / "build_article_change_sources.py")
    fallback_module = importlib.util.module_from_spec(fallback_spec)
    assert fallback_spec and fallback_spec.loader
    fallback_spec.loader.exec_module(fallback_module)
finally:
    builtins.__import__ = original_import
assert callable(fallback_module.prepare_https_environment)

# Een tijdelijke 403 van de publieke bron wordt beperkt en opnieuw geprobeerd;
# een release mag nooit sneuvelen op één korte rate-limitpiek.
old_urlopen, old_sleep, old_interval = MODULE.urlopen, MODULE.time.sleep, MODULE.REQUEST_INTERVAL_SECONDS
attempts, waits = [], []
def temporarily_denied(request, timeout):
    attempts.append((request.full_url, timeout))
    raise HTTPError(request.full_url, 403, "Forbidden", None, None)
MODULE.urlopen = temporarily_denied
MODULE.time.sleep = lambda seconds: waits.append(seconds)
MODULE.REQUEST_INTERVAL_SECONDS = 0
try:
    try:
        MODULE.fetch("https://wetten.overheid.nl/BWBR0044923/informatie")
    except MODULE.OfficialSourceUnavailable:
        pass
    else:
        raise AssertionError("Een aanhoudende 403 moet als tijdelijke officiële bronuitval worden gemeld.")
finally:
    MODULE.urlopen, MODULE.time.sleep, MODULE.REQUEST_INTERVAL_SECONDS = old_urlopen, old_sleep, old_interval
assert len(attempts) == 4
assert waits == [2, 4, 8]

HTML = """
<table><thead><tr><th></th><th colspan='4'>Ontstaansbron</th><th colspan='4'>Inwerkingtreding</th></tr>
<tr><th>Datum van inwerkingtreding</th><th>Terugwerkende kracht</th><th>Betreft</th><th>Ondertekening</th><th>Bekendmaking</th><th>Kamerstukken</th><th>Ondertekening</th><th>Bekendmaking</th><th>Opmerking</th></tr></thead>
<tbody><tr><td></td><td></td><td>Nieuwe-regeling</td><td>03-07-2018</td><td><a href='https://zoek.officielebekendmakingen.nl/stb-2018-292.html'>Stb. 2018, 292</a></td><td></td><td></td><td></td><td></td></tr>
<tr><td>01-01-2024</td><td></td><td>Wijziging</td><td>16-09-2020</td><td><a href='https://zoek.officielebekendmakingen.nl/stb-2020-400.html'>Stb. 2020, 400</a></td><td></td><td>05-04-2023</td><td><a href='https://zoek.officielebekendmakingen.nl/stb-2023-113.html'>Stb. 2023, 113</a></td><td></td></tr>
<tr><td></td><td></td><td>Nieuwe-regeling</td><td>03-07-2018</td><td><a href='https://zoek.officielebekendmakingen.nl/stb-2018-292.html'>Stb. 2018, 292</a></td><td></td><td>05-04-2023</td><td><a href='https://zoek.officielebekendmakingen.nl/stb-2023-113.html'>Stb. 2023, 113</a></td><td></td></tr></tbody></table>
"""

rows = MODULE.parse_change_overview(HTML)
assert len(rows) == 2
assert rows[0]["subject"] == "Nieuwe-regeling"
assert rows[0]["source_publication"]["label"] == "Stb. 2018, 292"
assert rows[0]["entry_publication"]["label"] == "Stb. 2023, 113"
assert rows[0]["entry_signed_date"] == "2023-04-05"
assert rows[1]["effective_date"] == "2024-01-01"
assert rows[1]["source_publication"]["label"] == "Stb. 2020, 400"
assert rows[1]["entry_publication"]["label"] == "Stb. 2023, 113"
assert rows[1]["entry_signed_date"] == "2023-04-05"
assert len(MODULE.canonical_change_events(rows + [dict(rows[0])])) == 2
print("Officiële artikelwijzigingstabel wordt kolomvast en als unieke juridische brongebeurtenissen gelezen.")
