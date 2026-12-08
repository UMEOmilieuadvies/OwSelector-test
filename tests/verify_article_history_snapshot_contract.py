#!/usr/bin/env python3
"""Contracttest voor de artikeltekst-vergelijking op officiële versies."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from article_history_common import article_numbers_in_paragraph, load_json

source = (ROOT / "tools" / "verify_article_history_snapshots.py").read_text(encoding="utf-8")
assert "/regeling-versies?" in source, "De officiële artikelversielijst ontbreekt."
assert "/afdrukken" in source, "De compacte officiële artikeltekst wordt niet vergeleken."
assert "article_notes" not in source, "Juridische wijzigingen mogen niet uit NvT-fragmenten worden afgeleid."
workflow = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
assert "tools/verify_article_history_snapshots.py" in workflow, "De publicatieworkflow gebruikt de geverifieerde artikelhistorie niet."
assert "tools/build_article_history.py" not in workflow, "De oude artikelhistorie-parser mag niet opnieuw worden gebruikt."
assert "tests/verify_article_history_cache.py" in workflow and '"$status" -ne 75' in workflow, (
    "Alleen tijdelijke bronuitval met een gevalideerde historie mag een fallback gebruiken."
)
graph = load_json(ROOT / "data" / "graph" / "bal_legal_graph.json", {})
assert len(article_numbers_in_paragraph(graph, "4.119")) == 13, "De BAL § 4.119-proef moet alle actuele artikelen omvatten."
print("Contract voor officiële artikelversievergelijking gecontroleerd.")
