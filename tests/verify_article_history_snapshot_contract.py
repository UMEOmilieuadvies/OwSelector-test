#!/usr/bin/env python3
"""Contracttest voor de artikeltekst-vergelijking op officiële versies."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from article_history_common import article_numbers_in_paragraph, load_json

source = (ROOT / "tools" / "verify_article_history_snapshots.py").read_text(encoding="utf-8")
assert "/regeling-versies?" in source, "De officiële artikelversielijst ontbreekt."
assert "article_metadata_from_html" in source and "regulation_snapshot" in source, (
    "De volledige officiële regelingversie moet als één gecontroleerde artikelopname worden verwerkt."
)
assert "--incremental" in source and "current_snapshots" in source, (
    "Artikelhistorie moet na de eerste backfill incrementeel kunnen worden bijgewerkt."
)
assert "SNAPSHOT_SCHEMA" in source and "[0-9][0-9a-z]*" in source and 'iwt.group(1) if iwt and iwt.group(1) else ""' in source, (
    "De snapshotparser moet brede officiële artikelnummers en cacheversies herkennen."
)
assert "article_notes" not in source, "Juridische wijzigingen mogen niet uit NvT-fragmenten worden afgeleid."
workflow = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
assert "tools/verify_article_history_snapshots.py" in workflow, "De publicatieworkflow gebruikt de geverifieerde artikelhistorie niet."
assert "tools/build_article_history.py" not in workflow, "De oude artikelhistorie-parser mag niet opnieuw worden gebruikt."
assert "tests/verify_article_history_cache.py" in workflow and '"$status" -ne 75' in workflow, (
    "Alleen tijdelijke bronuitval met een gevalideerde historie mag een fallback gebruiken."
)
assert "--all-current-articles" in workflow and "--incremental" in workflow and "verify_article_history_full_coverage.py" in workflow, (
    "De dagelijkse route moet alle catalogusregelingen incrementeel controleren en de volledige dekking bewaken."
)
graph = load_json(ROOT / "data" / "graph" / "bal_legal_graph.json", {})
assert len(article_numbers_in_paragraph(graph, "4.119")) == 13, "De BAL § 4.119-proef moet alle actuele artikelen omvatten."
print("Contract voor officiële artikelversievergelijking gecontroleerd.")
