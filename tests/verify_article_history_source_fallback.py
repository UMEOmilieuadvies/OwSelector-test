#!/usr/bin/env python3
"""Controleer dat alleen tijdelijke officiële bronuitval de fallback activeert."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("article_history_snapshot", ROOT / "tools" / "verify_article_history_snapshots.py")
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def unavailable(*_args, **_kwargs):
    raise URLError("Network is unreachable")


MODULE.urlopen = unavailable
try:
    MODULE.fetch("https://wetten.overheid.nl/BWBR0041330")
except MODULE.OfficialSourceUnavailable as error:
    assert "Network is unreachable" in str(error)
else:
    raise AssertionError("Tijdelijke officiële bronuitval moet herkenbaar blijven voor de strikte cachefallback.")

def timeout(*_args, **_kwargs):
    raise TimeoutError('leestijd verstreken')


MODULE.urlopen = timeout
try:
    MODULE.fetch("https://wetten.overheid.nl/BWBR0041330")
except MODULE.OfficialSourceUnavailable as error:
    assert 'leestijd verstreken' in str(error)
else:
    raise AssertionError('Een leestimeout moet als tijdelijke bronuitval worden herkend.')


def not_found(*_args, **_kwargs):
    raise HTTPError('https://wetten.overheid.nl/', 404, 'niet gevonden', {}, None)


MODULE.urlopen = not_found
try:
    MODULE.fetch("https://wetten.overheid.nl/BWBR0041330")
except HTTPError as error:
    assert error.code == 404
else:
    raise AssertionError('Een HTTP 404 mag niet als tijdelijke bronuitval worden behandeld.')

print("Tijdelijke officiële bronuitval activeert uitsluitend de gecontroleerde fallbackroute.")
