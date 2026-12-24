import sys
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import build_regulation_publication_history as source

url = 'https://example.invalid/'
with patch.object(source.time, 'sleep'), patch.object(source, 'urlopen', side_effect=HTTPError(url, 500, 'outage', {}, None)) as request:
    try:
        source.fetch_bytes(url)
    except source.OfficialSourceUnavailable:
        assert request.call_count == 4
    else:
        raise AssertionError('Tijdelijke HTTP-fout moet herkenbaar blijven')

with patch.object(source.time, 'sleep'), patch.object(source, 'urlopen', side_effect=HTTPError(url, 404, 'missing', {}, None)) as request:
    try:
        source.fetch_bytes(url)
    except HTTPError:
        assert request.call_count == 1
    else:
        raise AssertionError('Inhoudelijke HTTP-fout mag geen tijdelijke bronfout worden')

print('Tijdelijke bronuitval en inhoudelijke HTTP-fouten onderscheiden.')
