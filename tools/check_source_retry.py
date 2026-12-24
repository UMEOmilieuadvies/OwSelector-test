"""Beperk herstarts na bronuitval; voortgang zet de teller terug."""
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
failures = data.get('consecutive_source_failures')
if data.get('schema_version') != 1 or not isinstance(failures, int) or failures < 1:
    raise SystemExit('Geen geldig controlepunt met bronfout; automatische herstart uitgeschakeld.')
if failures > 5:
    raise SystemExit(f'Limiet bereikt na vijf herstarts zonder voortgang (fout {failures}).')
print(f'Bronfout {failures} sinds laatste voortgang; herstart {failures}/5 toegestaan.')
