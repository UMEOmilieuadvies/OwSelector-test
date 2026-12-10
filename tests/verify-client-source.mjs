import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const configSource=fs.readFileSync('js/app-config.js','utf8');
const context={window:{},Object};
vm.runInNewContext(configSource,context,{filename:'js/app-config.js'});
const config=context.window.OWZ_CONFIG;
assert.equal(config.environment,'test','De testomgeving moet expliciet zijn ingesteld.');
const declaredVersion=fs.readFileSync('VERSION','utf8').trim();
assert.equal(config.version,declaredVersion,'Configuratie en testversie moeten gelijk lopen.');
assert.equal(JSON.parse(fs.readFileSync('release.json','utf8')).version,declaredVersion,'release.json en testversie moeten gelijk lopen.');
assert.match(config.version,/^\d+\.\d+(?:[a-z])?-test$/,'Het testversienummer moet geldig zijn.');
assert.equal(config.supabase.url,'https://lemcbncvqcsffatsxpdq.supabase.co','Alleen de test-Supabase is toegestaan.');
assert.equal(config.storage.favoritesKey,'owz_test_favorites','Testfavorieten moeten een eigen opslag gebruiken.');
assert.equal(config.storage.favoriteRecoveryCodeKey,'owz_test_favorite_recovery_code','De herstelcode moet een eigen testsleutel gebruiken.');
assert.equal(config.storage.releaseWelcomeSeenKey,'owz_test_release_welcome_seen','De wijzigingsmelding moet een eigen testsleutel gebruiken.');
assert.equal(config.storage.releaseWelcomeNeverKey,'owz_test_release_welcome_never','De keuze voor wijzigingsmeldingen moet een eigen testsleutel gebruiken.');
assert.equal(config.storage.regulationUpdatesSeenKey,'owz_test_regulation_updates_seen','De regelingwijzigingen moeten een eigen testsleutel gebruiken.');
assert.match(fs.readFileSync('js/app.js','utf8'),/function favoriteCodeIsStored\(\)/,'De toepassing moet aantoonbaar maken of de herstelcode in deze browser is bewaard.');
assert.match(fs.readFileSync('js/app.js','utf8'),/herstelcode is niet in deze browser bewaard/i,'Een niet-bewaarde herstelcode moet duidelijk worden gemeld.');
assert.match(fs.readFileSync('js/app.js','utf8'),/Na herladen moet u hem opnieuw invoeren/,'Een tijdelijk gebruikte herstelcode moet duidelijk worden gemeld.');
assert.ok(config.regulations.length>=7,'De kernset van regelingen ontbreekt.');
assert.equal(new Set(config.regulations.map(regulation=>regulation.id)).size,config.regulations.length,'Regelingcodes moeten uniek zijn.');
assert.ok(config.regulations.some(regulation=>regulation.id==='IWO'&&regulation.bwb==='BWBR0043660'),'De Invoeringswet Omgevingswet ontbreekt.');
const notesCatalog=JSON.parse(fs.readFileSync('nvt_catalog.json','utf8'));
assert.ok(notesCatalog.regulations.some(regulation=>regulation.id==='IWO'&&regulation.bwb==='BWBR0043660'),'De toelichtingscatalogus mist de Invoeringswet Omgevingswet.');
const clientRegulations=new Map(config.regulations.map(regulation=>[regulation.id,regulation]));
const notesRegulations=new Map(notesCatalog.regulations.map(regulation=>[regulation.id,regulation]));
assert.deepEqual([...clientRegulations.keys()].sort(),[...notesRegulations.keys()].sort(),'App en NvT-catalogus moeten exact dezelfde regelingen bevatten.');
for(const [id,regulation] of notesRegulations){
  assert.equal(clientRegulations.get(id).bwb,regulation.bwb,`${id}: app en NvT-catalogus hebben verschillende BWB-identiteiten.`);
  assert.ok(typeof regulation.source_xml==='string'&&regulation.source_xml.endsWith('.xml'),`${id}: NvT-catalogus mist de actuele bron-XML.`);
  assert.equal(clientRegulations.get(id).file,regulation.graph_file,`${id}: app en bronbouw hebben verschillende grafiekbestanden.`);
  assert.ok(typeof regulation.graph_file==='string'&&regulation.graph_file.endsWith('_legal_graph.json'),`${id}: NvT-catalogus mist het juridische grafiekbestand.`);
}
const source=fs.readFileSync('js/app.js','utf8');
assert.ok(!source.includes('pqpsajcjydvagrfxfeye'),'Productie-Supabase mag niet in de testcode voorkomen.');
assert.ok(!source.includes("const VERSION='"),'Versie hoort alleen in app-config.js te staan.');
assert.match(source,/CONFIG\.storage\|\|\{\}/,'Browseropslag moet uit de centrale omgevingsconfiguratie komen.');
assert.ok(!source.includes("CONFIG.environment!=='test'"),'De hoofdapp mag niet vast op de testomgeving zijn ingesteld.');
assert.ok(!source.includes("owz_test_favorite_recovery_code"),'De hoofdapp mag geen vaste testsleutel bevatten.');
for(const file of fs.readdirSync('js').filter(name=>name.endsWith('.js')&&name!=='app-config.js').map(name=>`js/${name}`)){
  const clientSource=fs.readFileSync(file,'utf8');
  assert.ok(!/https:\/\/[^\s"']+\.supabase\.co/.test(clientSource),`${file} mag geen eigen Supabase-adres bevatten.`);
  assert.ok(!clientSource.includes('sb_publishable_'),`${file} mag geen eigen openbare Supabase-sleutel bevatten.`);
}
for(const file of ['js/app.js','js/qna.js','js/beheer.js']){
  assert.match(fs.readFileSync(file,'utf8'),/OWZ_CONFIG|CONFIG/,`${file} moet de centrale omgevingsconfiguratie gebruiken.`);
}
const regulationUpdates=fs.readFileSync('js/regulation-updates.js','utf8');
assert.match(regulationUpdates,/OWZ_CONFIG|config/,`js/regulation-updates.js moet de centrale omgevingsconfiguratie gebruiken.`);
assert.ok(!regulationUpdates.includes('owz_test_regulation_updates_seen'),`js/regulation-updates.js mag geen testsleutel hardcoderen.`);
const updateListeners=new Map();
const updateStorage=new Map();
const updateDialog={
  returnValue:'ok',
  addEventListener(event,listener){updateListeners.set(event,listener);},
  showModal(){this.open=true;}
};
const updateContext={
  OWZ_CONFIG:config,
  document:{getElementById:id=>id==='regulationUpdateModal'?updateDialog:id==='regulationUpdateChanges'?{}:null},
  localStorage:{
    getItem:key=>updateStorage.get(key)||null,
    setItem:(key,value)=>updateStorage.set(key,value)
  },
  fetch:async()=>({ok:true,json:async()=>({new_entries:[{id:'BAL:Stb. 2026, 1',regulation_name:'BAL',summary:'Proef',published_date:'2026-01-01',effective_date:'2026-02-01'}]})})
};
vm.runInNewContext(regulationUpdates,updateContext,{filename:'js/regulation-updates.js'});
await new Promise(resolve=>setTimeout(resolve,0));
assert.equal(updateDialog.open,true,'De wijzigingsmelding moet bij een onbekende officiële wijziging openen.');
updateListeners.get('close')();
assert.deepEqual(JSON.parse(updateStorage.get(config.storage.regulationUpdatesSeenKey)),['BAL:Stb. 2026, 1'],'De wijzigingsmelding moet uitsluitend de omgevingsspecifieke opslag gebruiken.');
for(const name of ['searchVariants','buildIndex','chooseReg','setupEvents','setupReleaseWelcome','showReleaseWelcomeIfNeeded','load']){
  assert.match(source,new RegExp(`function ${name}\\(`),`Ontbrekende startfunctie: ${name}`);
}
assert.match(source,/if\(!notes\.length\)return;/,'Zonder releasenotities mag het wijzigingsvenster niet verschijnen.');
assert.match(source,/data\?\.user_notes/,'Het wijzigingsvenster mag uitsluitend gebruikerswijzigingen tonen.');
assert.ok(!source.includes('Voor deze versie is geen korte wijzigingssamenvatting beschikbaar.'),'Een lege wijzigingssamenvatting mag geen venster meer opleveren.');
assert.match(source,/function searchVariantHint\(query\)/,'Zoeken moet gecontroleerde woordafleidingen kunnen toelichten.');
assert.match(source,/function updateSearchHint\(\)/,'De zoeker moet duidelijk maken wanneer woordafleidingen worden gebruikt.');
assert.match(source,/function groupSearchResults\(entries\)/,'Zoekresultaten moeten juridisch gegroepeerd kunnen worden weergegeven.');
assert.match(source,/data-search-view="grouped"/,'De gegroepeerde zoekweergave moet de standaardkeuze zijn.');
assert.match(source,/data-search-view="articles"/,'De gebruiker moet zoekresultaten tot artikelen kunnen beperken.');
assert.match(fs.readFileSync('index.html','utf8'),/id="searchHint"/,'De zoekhulp moet een toegankelijke vaste plek hebben.');
assert.match(fs.readFileSync('css/app.css','utf8'),/minmax\(260px,50ch\)/,'De zoekbalk moet op grote schermen bewust compact blijven.');
console.log('Clientconfiguratie en kritieke startfuncties zijn gecontroleerd.');
assert.match(fs.readFileSync('index.html','utf8'),/js\/app-config\.js[\s\S]*js\/app\.js/,'Configuratie moet vóór de applicatie laden.');
assert.match(fs.readFileSync('index.html','utf8'),/js\/app-behavior\.js[\s\S]*js\/app\.js/,'De gedeelde gedragslaag moet vóór de applicatie laden.');
assert.match(fs.readFileSync('index.html','utf8'),/js\/app-navigation\.js[\s\S]*js\/app\.js/,'De navigatiemodule moet vóór de applicatie laden.');
assert.match(fs.readFileSync('index.html','utf8'),/js\/app-data-loading\.js[\s\S]*js\/app\.js/,'De laadmodule moet vóór de applicatie laden.');
assert.match(fs.readFileSync('index.html','utf8'),/js\/app-viewer\.js[\s\S]*js\/app\.js/,'De viewermodule moet vóór de applicatie laden.');
assert.ok(fs.existsSync('tests/verify-critical-workflows.mjs'),'De gedragstest voor kritieke gebruikersstromen ontbreekt.');
for(const page of ['qna.html','beheer.html']){
  const pageSource=fs.readFileSync(page,'utf8');
  assert.match(pageSource,/js\/app-config\.js[\s\S]*js\/(qna|beheer)\.js/,`${page} moet de configuratie vóór de eigen code laden.`);
}

assert.ok(source.includes('FAVORITES_KEY'),'Favorieten moeten de omgevingsspecifieke opslag gebruiken.');
assert.match(source,/function openFavoriteConsent\(node=null\)/,'De eerste favoriet moet een foutafhandelende toestemmingsstroom hebben.');
assert.match(source,/data-start-online-favorites/,'Favorieten moeten ook zonder ster zichtbaar online kunnen worden gestart.');
assert.match(source,/FAVORITES_CONSENT_OPEN_FAILED/,'Een geblokkeerd toestemmingsvenster mag niet stilzwijgend mislukken.');
assert.ok(!source.includes("localStorage.getItem('owz_favorites')"),'De gedeelde favorietensleutel mag niet meer worden gelezen.');
assert.match(source,/function groupBackReferenceRows\(rows\)/,'Terugverwijzingen moeten per bronartikel gegroepeerd kunnen worden.');
assert.match(source,/backReferenceFindings/,'Elke afzonderlijke vindplaats moet als eigen klikbare keuze worden weergegeven.');
assert.match(source,/externalReferenceRows\(context\)\.find\(item=>item\.index===Number\(index\)\)/,'De contextverwijzing moet de oorspronkelijke bronindex gebruiken.');
assert.match(source,/function openBackReferenceArticle\(row,target\)/,'Een terugverwijzing moet het volledige bronartikel kunnen openen.');
assert.match(source,/function renderAppendixReferenceContext\(source,row,context\)/,'Een terugverwijzing uit een bijlage moet de bijlagecontext tonen.');
assert.match(source,/function appendixReferenceMatch\(appendix,anchor\)/,'De concrete vindplaats moet aan het juiste bijlageonderdeel worden gekoppeld.');
assert.match(source,/Open volledige bijlage/,'Een terugverwijzing uit een bijlage moet een volledige bronweergave kunnen openen.');
assert.match(source,/referenceHighlight:\{articleId:nid\(article\),sourceId:nid\(source\)/,'De concrete vindplaats in het bronartikel moet worden gemarkeerd.');
assert.match(source,/BEHAVIOR\.referenceContext/,'Het geopende bronartikel moet de relatie met het oorspronkelijke artikel uitleggen.');
assert.match(source,/NAVIGATION\.roots/,'De hoofdapp moet de navigatiemodule gebruiken.');
assert.match(source,/DATA_LOADING\.regulations/,'De hoofdapp moet de laadmodule gebruiken.');
assert.match(source,/VIEWER\.breadcrumbs/,'De hoofdapp moet de viewermodule gebruiken.');
assert.match(fs.readFileSync('js/app-behavior.js','utf8'),/Dit volledige artikel/,'De gedeelde terugverwijzingstekst ontbreekt.');
assert.match(source,/openBackReferenceArticle\(row,context\)/,'Contextuele terugverwijzingen moeten dezelfde volledige-artikelweergave gebruiken.');
assert.match(source,/openBackReferenceArticle\(row,target\)/,'Terugverwijzingen op paragraafniveau moeten dezelfde volledige-artikelweergave gebruiken.');
assert.match(source,/function openInternalBackReference\(index\).*INTERNAL_BACK_REFERENCE_ATTACHMENT_OPEN/s,'Een interne bijlageverwijzing moet als volledige bijlage in kolom 3 kunnen openen.');
assert.match(fs.readFileSync('tools/build_back_references.py','utf8'),/article_numbers_from_appendix_title/,'Bijlagekoppen moeten als bron voor terugverwijzingen worden verwerkt.');
assert.ok(fs.existsSync('tests/verify_appendix_back_references.py'),'De controle op bijlagekopverwijzingen ontbreekt.');
console.log('Terugverwijzingen zijn gegroepeerd en vindplaatsen openen gericht.');
assert.match(source,/function renderArticleFavoriteAction\(ar\)/,'Artikelen in kolom 2 moeten een favorietenactie tonen.');
assert.match(source,/data-article-favorite/,'De favorietenknop in kolom 2 moet een artikel identificeren.');
console.log('Artikelen in kolom 2 kunnen als favoriet worden bewaard.');
assert.match(source,/function renderArticleNotesAction\(ar\)/,'BAL-artikelen moeten een toelichtingsactie kunnen tonen.');
assert.ok(fs.existsSync('article-notes.html'),'De pagina met de artikelsgewijze toelichting ontbreekt.');
assert.ok(fs.existsSync('js/article-notes.js'),'De bediening van de artikelsgewijze toelichting ontbreekt.');
assert.ok(fs.existsSync('data/article_notes_bal_chapter4.json'),'De gecontroleerde BAL-toelichtingsgegevens ontbreken.');
assert.ok(fs.existsSync('tools/build_article_notes_all.py'),'De bouwer voor bijlage-toelichtingen ontbreekt.');
assert.match(fs.readFileSync('tools/build_article_notes_all.py','utf8'),/source_location_status/,'De NvT-bouwer moet de status van de officiële vindplaats vastleggen.');
assert.match(fs.readFileSync('tools/build_article_notes_all.py','utf8'),/allow_linked_appendix_notes/,'Een bijlage mag alleen afgeleide toelichting krijgen met een aantoonbare officiële NvT-inhoudsopgave.');
assert.match(fs.readFileSync('tools/build_article_notes_all.py','utf8'),/if allow_linked_appendix_notes else ''/,'Een onbetrouwbare bijlagekop mag niet als directe toelichting worden gepubliceerd.');
assert.match(fs.readFileSync('tools/build_amendment_links.py','utf8'),/source_anchor/,'Wijzigingsnota\'s moeten een exact officieel bronanker kunnen bewaren.');
assert.match(fs.readFileSync('js/article-notes.js','utf8'),/Open de officiële vindplaats/,'De NvT-pagina moet onderscheid maken tussen een vindplaats en een hele publicatie.');
assert.ok(fs.existsSync('tests/verify_appendix_notes.py'),'De broncontrole voor bijlagetoelichtingen ontbreekt.');
assert.match(source,/function renderAppendixNotesAction\(a\)/,'Bijlagen moeten een toelichtingsactie kunnen tonen.');
assert.match(source,/appendix_notes_index\.json/,'De bijlageactie moet alleen verschijnen bij beschikbare toelichting.');
console.log('De testfunctie voor artikelsgewijze toelichting is aanwezig.');
assert.ok(fs.existsSync('tools/build_integrated_nvt.py'),'De bouwer voor de geïntegreerde NVT ontbreekt.');
assert.ok(fs.existsSync('tests/verify_integrated_nvt.py'),'De structuurcontrole voor de geïntegreerde NVT ontbreekt.');
assert.match(fs.readFileSync('nvt.html','utf8'),/id="nvtSearch"/,'De geïntegreerde NVT moet een eigen zoekveld hebben.');
assert.match(fs.readFileSync('js/nvt.js','utf8'),/integrated_index\.json/,'De geïntegreerde NVT moet haar eigen index laden.');
console.log('De geïntegreerde, doorzoekbare NVT is aanwezig.');
assert.match(source,/function loadAboutVisits\(\)/,'De Over-sectie moet bezoekcijfers kunnen laden.');
assert.match(source,/site_visit_monthly/,'De Over-sectie moet de maandelijkse bezoekcijfers gebruiken.');
assert.match(fs.readFileSync('index.html','utf8'),/id="aboutVisits"/,'De Over-sectie mist de plaats voor bezoekcijfers.');
assert.ok(!source.includes('/^1\\.1g-test$/'),'De startcontrole mag niet op één vaste testversie zijn vastgezet.');
assert.ok(fs.existsSync('tests/verify-legal-text-formatting.mjs'),'De opmaakcontrole voor gebouwde juridische teksten ontbreekt.');
assert.match(fs.readFileSync('.github/workflows/pages.yml','utf8'),/node tests\/verify-legal-text-formatting\.mjs/,'De testpublicatie moet de opmaakcontrole voor juridische teksten uitvoeren.');
assert.ok(fs.existsSync('tools/verify_legal_identity.py'),'De importcontrole voor juridische identiteiten ontbreekt.');
assert.match(fs.readFileSync('tools/build_all.py','utf8'),/verify_legal_identity\.py/,'De graphbouw moet dubbele juridische sleutels afkeuren.');
const staticPages=['index.html','help.html','qna.html','nvt.html','beheer.html','historie.html','article-notes.html'];
for(const page of staticPages){
  const pageSource=fs.readFileSync(page,'utf8');
  assert.ok(pageSource.includes('__OWZ_VERSION__'),`${page} moet de centrale versieplaatsaanduiding gebruiken.`);
}
const indexSource=fs.readFileSync('index.html','utf8');
assert.ok(indexSource.includes('Testomgeving — wijzigingen zijn nog niet definitief.'),'De testpagina moet een zichtbare testaanduiding hebben.');
console.log('Teststart en releasepagina gebruiken geen vast testversienummer.');
assert.match(source,/'Testfase':'testing'/,'De status Testfase moet ongewijzigd uit Supabase worden weergegeven.');
console.log('De opmerkingenstatus Testfase wordt rechtstreeks weergegeven.');
