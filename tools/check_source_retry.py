"""Beperk herstarts na bronuitval; voortgang zet de teller terug."""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
if len(sys.argv) > 2 and sys.argv[2] == '--record-failure':
    from build_article_change_sources import save_checkpoint
    data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if data and (data.get('schema_version') != 1 or not isinstance(data.get('articles'), dict)):
        raise SystemExit('Ongeldig controlepunt; automatische herstart uitgeschakeld.')
    previous = data.get('consecutive_source_failures', 0)
    if not isinstance(previous, int) or previous < 0:
        raise SystemExit('Ongeldige foutteller; automatische herstart uitgeschakeld.')
    failures = previous + 1
    save_checkpoint(path, data.get('articles', {}), failures)
    print(f'Regelingbron tijdelijk onbereikbaar; geen nieuwe voortgang, bronfout {failures}.')
    raise SystemExit(0)

data = json.loads(path.read_text(encoding='utf-8'))
failures = data.get('consecutive_source_failures')
if data.get('schema_version') != 1 or not isinstance(failures, int) or failures < 1:
    raise SystemExit('Geen geldig controlepunt met bronfout; automatische herstart uitgeschakeld.')
if failures > 5:
    raise SystemExit(f'Limiet bereikt na vijf herstarts zonder voortgang (fout {failures}).')
print(f'Bronfout {failures} sinds laatste voortgang; herstart {failures}/5 toegestaan.')
