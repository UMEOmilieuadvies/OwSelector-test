import assert from 'node:assert/strict';
import fs from 'node:fs';

const smoke = fs.readFileSync('tools/verify_preproduction_browser.mjs', 'utf8');
const workflow = fs.readFileSync('.github/workflows/preproduction-smoke.yml', 'utf8');
const app = fs.readFileSync('js/app.js', 'utf8');

assert.match(smoke, /browser\.newContext\(\)/, 'Iedere browserpoging moet een schone context gebruiken.');
assert.match(smoke, /dismissReleaseWelcome/, 'De browserproef moet het wijzigingsvenster beheersen.');
assert.match(smoke, /const dialog = page\.locator\('#releaseWelcomeModal\[open\]'\);[\s\S]*const regulationUpdate = page\.locator\('#regulationUpdateModal\[open\]'\);/, 'De browserproef moet de bovenste versiemelding vóór de melding over nieuwe regels sluiten.');
assert.match(smoke, /searchInput'\)\.press\('Enter'\)/, 'De browserproef moet zoeken via de stabiele Enter-handeling.');
assert.match(smoke, /Zoek in \$\{configured\.name\}…/, 'De browserproef moet de zichtbare eindtoestand van de regelingwissel afwachten.');
assert.match(smoke, /Startregeling: \$\{configured\.name\}\./, 'De browserproef moet bevestigen dat de regelingwissel volledig is verwerkt.');
assert.doesNotMatch(smoke, /waitForFunction\(\(\) => !document\.getElementById\('searchButton'\)\?\.disabled/, 'De browserproef mag niet wachten op de timinggevoelige knopstatus.');
assert.match(smoke, /data-result-type="article"/, 'De browserproef moet expliciet een artikel selecteren.');
assert.match(smoke, /data-article-result/, 'De browserproef moet een stabiele artikelidentificatie gebruiken.');
assert.match(smoke, /page\.screenshot/, 'De browserproef moet bij een fout diagnose vastleggen.');
assert.ok(smoke.includes(String.raw`/article-notes\.html\?/`), 'De browserproef moet de echte URL van de NvT-pagina herkennen.');
assert.ok(!smoke.includes(String.raw`/article-notes\\.html\\?/`), 'De browserproef mag de NvT-URL niet dubbel escapen.');
assert.match(workflow, /npm ci/, 'Browserafhankelijkheden moeten uit het lockbestand worden geïnstalleerd.');
assert.match(workflow, /ubuntu-24\.04/, 'De browserrunner moet bewust zijn gekozen.');
assert.match(workflow, /concurrency:/, 'Overlappende browserproeven moeten worden voorkomen.');
assert.match(workflow, /upload-artifact@v5/, 'Browserdiagnose moet bij een fout beschikbaar zijn.');
assert.match(app, /data-result-type/, 'Zoekresultaten moeten hun juridische type aanbieden.');
assert.match(app, /type\(r\.node\)==='article'\?` data-article-result/, 'Alleen artikelen mogen een artikeltestidentiteit krijgen.');

console.log('Het contract voor de browser-smoketest is gecontroleerd.');
