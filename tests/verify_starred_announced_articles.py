"""Een aangekondigd sterartikel is niet de reeds geldende naamgenoot."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import article_history_common as common
import verify_article_history_snapshots as history

html = '<div class="artikel" id="Hoofdstuk4_Afdeling4.4_Paragraaf4.4.5_1_Artikel4.160f"><a data-label-id="17749894">vergelijk</a></div>'
item = history.article_metadata_from_html(html)['4.160f']
assert item['route'] == 'Hoofdstuk4/Afdeling4.4/Paragraaf4.4.5_1/Artikel4.160f'
assert history.comparison_url('BWBR0041297', '2026-12-18', '2026-12-02', item['route']).endswith('#Hoofdstuk4_Afdeling4.4_Paragraaf4.4.5_1_Artikel4.160f')

xml = '''<toestand>
<artikel status="goed" label="Artikel 4.160f" bron="Stb.2026-103" />
<artikel status="goed" label="Artikel 4.160g" bron="Stb.2026-103" />
<artikel status="nogniet" label="Artikel 4.160f*" bron="Stb.2026-474" publicatie_bron="2026-12-17" bwb-ng-variabel-deel="/Hoofdstuk4/Afdeling4.4/Paragraaf4.4.5_2/Artikel4.160f" />
<artikel status="nogniet" label="Artikel 4.160g*" bron="Stb.2026-474" publicatie_bron="2026-12-17" bwb-ng-variabel-deel="/Hoofdstuk4/Afdeling4.4/Paragraaf4.4.5_2/Artikel4.160g" />
</toestand>'''
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    (root / 'data' / 'source').mkdir(parents=True)
    (root / 'data' / 'graph').mkdir()
    source = root / 'data' / 'source' / 'bbl.xml'
    source.write_text(xml, encoding='utf-8')
    (root / 'data' / 'graph' / 'bbl.json').write_text(json.dumps({'nodes': [
        {'type': 'article', 'number_display': number}
        for number in ('4.160f', '4.160g', '4.160f*', '4.160g*')
    ]}), encoding='utf-8')
    pending = common.not_yet_in_force_articles(source)
    assert set(pending) == {'4.160f*', '4.160g*'}
    assert all(item['official_publication'] == 'Stb.2026-474' and not item['effective_date'] for item in pending.values())
    assert pending['4.160f*']['source_route'].endswith('Paragraaf4.4.5_2/Artikel4.160f')
    with patch.object(history, 'ROOT', root):
        result = history.pending_articles_not_in_official_snapshot(
            {'id': 'BBL', 'source_xml': 'bbl.xml', 'graph_file': 'bbl.json'},
            {'4.160f': {}, '4.160g': {}})
    assert result == pending, 'Sterartikelen moeten afzonderlijk als aangekondigd worden vastgelegd'
    old_route = 'Hoofdstuk4/Afdeling4.4/Paragraaf4.4.5/1/Artikel4.160f'
    records = {'BBL:4.160f': {'official_url': history.official_page('BWBR0041297', '2026-12-18', old_route), 'entries': []}}
    states = {'BBL': {'articles': {'17749894': {'number': '4.160f', 'route': old_route}}}}
    coverage = {'BBL': {'complete': True, 'current_version': '2026-12-18'}}
    with patch.object(history, 'pending_articles_not_in_official_snapshot', return_value={}):
        updated, snapshot, _ = history.incremental({'id': 'BBL', 'bwb': 'BWBR0041297'}, '2026-12-18', records, states, coverage, root)
    assert snapshot['17749894']['route'] == item['route']
    assert updated['BBL:4.160f']['official_url'].endswith('/' + item['route'])
    assert updated['BBL:4.160f']['entries'] == [], 'Technisch routeherstel is geen juridische wijziging'
    snapshot['17749894']['route'] = old_route
    updated['BBL:4.160f']['official_url'] = 'https://example.invalid/andere-bron'
    with patch.object(history, 'pending_articles_not_in_official_snapshot', return_value={}):
        try:
            history.incremental({'id': 'BBL', 'bwb': 'BWBR0041297'}, '2026-12-18', updated, states, coverage, root)
        except RuntimeError as error:
            assert 'niet veilig' in str(error)
        else:
            raise AssertionError('Een niet-herleidbare oude bronroute mag niet worden aangepast')

print('Geldende en aangekondigde BBL-artikelen met gelijke nummers blijven gescheiden.')
