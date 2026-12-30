import json
import sys
import tempfile
import time
import subprocess
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import build_article_change_sources as source

records = {f'BAL:{i}': {'regulation': 'BAL', 'verification': 'official_text_comparison',
                        'official_url': f'https://wetten.overheid.nl/item/{i}', 'article': str(i)}
           for i in range(4)}
calls = []
fail = '1'


def get_overview(record):
    calls.append(record['official_url'])
    time.sleep(0.03)
    if fail and record['article'] == fail:
        raise source.OfficialSourceUnavailable('tijdelijk onbereikbaar')
    return {'official_url': record['official_url'], 'overview_url': record['official_url'] + '/informatie',
            'verification': 'official_article_change_overview',
            'entries': [{'subject': 'Wijziging', 'source_publication': {'label': 'bron'}}]}


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    history, output, checkpoint = (root / name for name in ('history.json', 'output.json', 'checkpoint.json'))
    history.write_text(json.dumps({'articles': records}), encoding='utf-8')
    argv = ['test', '--history', str(history), '--output', str(output), '--checkpoint', str(checkpoint),
            '--regulation', 'BAL', '--workers', '1', '--write']
    with patch.object(sys, 'argv', argv), patch.object(source, 'ROOT', root), patch.object(source, 'load_regulations', return_value=[{'id': 'BAL'}]), \
         patch.object(source, 'overview_for_record', side_effect=get_overview):
        try:
            source.main()
        except source.OfficialSourceUnavailable:
            pass
        else:
            raise AssertionError('Bronuitval moet herkenbaar blijven')
        assert not output.exists(), 'Onvolledige gegevens mogen niet gepubliceerd worden'
        state = json.loads(checkpoint.read_text(encoding='utf-8'))
        assert state['consecutive_source_failures'] == 1
        saved = state['articles']
        assert 'BAL:0' in saved and 'BAL:1' not in saved
        assert len(calls) <= 3, 'Wachtrij is niet gestopt'
        calls.clear()
        try:
            source.main()
        except source.OfficialSourceUnavailable:
            pass
        else:
            raise AssertionError('Tweede bronuitval moet herkenbaar blijven')
        assert json.loads(checkpoint.read_text(encoding='utf-8'))['consecutive_source_failures'] == 2
        calls.clear()
        fail = '2'
        try:
            source.main()
        except source.OfficialSourceUnavailable:
            pass
        else:
            raise AssertionError('Bronuitval na voortgang moet herkenbaar blijven')
        assert json.loads(checkpoint.read_text(encoding='utf-8'))['consecutive_source_failures'] == 1, 'Voortgang moet de foutteller resetten'
        calls.clear()
        fail = None
        source.main()
        assert records['BAL:0']['official_url'] not in calls, 'Gecontroleerd artikel moet worden hervat'
        assert json.loads(output.read_text(encoding='utf-8'))['coverage']['BAL']['complete']
        assert json.loads(checkpoint.read_text(encoding='utf-8'))['consecutive_source_failures'] == 0
        state = json.loads(checkpoint.read_text(encoding='utf-8'))
        state['consecutive_source_failures'] = 3
        checkpoint.write_text(json.dumps(state), encoding='utf-8')
        with patch.dict('os.environ', {'OWZ_HISTORY_SOURCE_UNAVAILABLE': 'true'}):
            calls.clear()
            source.main()
        assert not calls, 'Reeds gecontroleerde artikelen moeten behouden blijven'
        assert json.loads(checkpoint.read_text(encoding='utf-8'))['consecutive_source_failures'] == 3, 'Geen voortgang mag de foutteller niet resetten'
        records['BAL:0']['official_url'] += '/changed'
        history.write_text(json.dumps({'articles': records}), encoding='utf-8')
        calls.clear()
        source.main()
        assert records['BAL:0']['official_url'] in calls, 'Gewijzigde artikelbron moet opnieuw gecontroleerd worden'
        (root / 'data').mkdir()
        (root / 'data' / 'regulation_publication_history.json').write_text(
            json.dumps({'entries': {'BAL': [{'id': 'nieuw'}]}}), encoding='utf-8')
        calls.clear()
        source.main()
        assert len(calls) == len(records), 'Nieuwe regelingpublicatie moet alle artikelen verversen'
    for expected in range(1, 7):
        subprocess.run([sys.executable, str(ROOT / 'tools' / 'check_source_retry.py'), str(checkpoint), '--record-failure'], check=True)
        decision = subprocess.run([sys.executable, str(ROOT / 'tools' / 'check_source_retry.py'), str(checkpoint)], capture_output=True)
        assert (decision.returncode == 0) == (expected <= 5), f'Verkeerd herstartbesluit bij fout {expected}'

print('Hervatting, bronuitval en wijziging van brongegevens gecontroleerd.')
