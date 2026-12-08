import assert from 'node:assert/strict';
import fs from 'node:fs';

const app=fs.readFileSync('js/app.js','utf8');
const page=fs.readFileSync('js/article-history.js','utf8');
const builder=fs.readFileSync('tools/verify_article_history_snapshots.py','utf8');
assert.match(app,/function verifiedArticleHistoryRecord\(ar\)/,'Alleen geverifieerde historie mag een teller krijgen.');
assert.match(app,/record\?\.verification==='official_text_comparison'/,'De teller mag oude nulresultaten niet tonen.');
assert.match(page,/record\.verification!=='official_text_comparison'/,'De historiepagina mag geen ongeverifieerde records presenteren.');
assert.match(builder,/--write-history/,'De gecontroleerde versievergelijking moet historie kunnen schrijven.');
assert.match(builder,/"official_text_comparison"/,'Gegenereerde historie moet haar verificatiemethode vastleggen.');

assert.ok(fs.existsSync('data/article_history.json'),'De geverifieerde basisset voor tijdelijke bronuitval ontbreekt.');
{
  const data=JSON.parse(fs.readFileSync('data/article_history.json','utf8'));
  const records=Object.entries(data.articles||{}).filter(([,record])=>record?.verification==='official_text_comparison');
  for(const [key,record] of records){
    assert.equal(record.modification_count,record.entries.length,`${key}: teller en bronmomenten lopen uiteen.`);
    assert.ok(record.entries.every(entry=>entry.source_url&&entry.from_version&&entry.to_version),`${key}: geverifieerd record mist bron- of versiegegevens.`);
  }
}
console.log('Geverifieerde artikelhistorie wordt uitsluitend uit officiële tekstvergelijkingen opgebouwd.');
