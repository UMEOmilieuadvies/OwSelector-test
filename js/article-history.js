'use strict';
(() => {
const REGS=Object.fromEntries((globalThis.OWZ_CONFIG?.regulations||[]).map(regulation=>[regulation.id,regulation]));
const esc=value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const date=value=>/^\d{4}-\d{2}-\d{2}$/.test(String(value||''))?String(value).split('-').reverse().join('-'):String(value||'onbekend');
const params=new URLSearchParams(location.search),regId=String(params.get('regeling')||'').toUpperCase(),article=String(params.get('artikel')||'').trim(),reg=REGS[regId];
const title=document.getElementById('historyTitle'),subtitle=document.getElementById('historySubtitle'),content=document.getElementById('historyContent');
function officialUrl(record){return record?.official_url||`https://wetten.overheid.nl/${reg.bwb}/informatie`}
function changeLabel(entry){return({ingevoerd:'Artikel ingevoerd',gewijzigd:'Artikeltekst gewijzigd',verplaatst:'Artikel verplaatst of hernummerd'})[entry.change_type]||'Artikeltekst gewijzigd'}
function row(entry){const source=entry.source_url?`<a href="${esc(entry.source_url)}" target="_blank" rel="noopener noreferrer">${esc(entry.source||'Officiële tekstvergelijking')} ↗</a>`:esc(entry.source||'Officiële bron');return `<article class="historyItemCard"><h2>${esc(changeLabel(entry))} per ${esc(date(entry.effective_date))}</h2>${entry.published_date?`<p>Bekendgemaakt: ${esc(date(entry.published_date))}</p>`:''}${entry.signed_date?`<p>Ondertekend: ${esc(date(entry.signed_date))}</p>`:''}<p class="historySource">${source}</p></article>`}
function publication(item){const label=String(item?.label||'').trim(),url=String(item?.url||'').trim();if(!label)return '—';return url?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)} ↗</a>`:esc(label)}
function sourceOverview(sources,key){const exact=sources?.articles?.[key];return exact?.verification==='official_article_change_overview'?exact:null}
function sourceRows(overview){const rows=Array.isArray(overview?.entries)?overview.entries:[];if(!rows.length)return '';return `<section class="officialChangeOverview"><div class="officialChangeHeading"><div><h2>Officieel wijzigingenoverzicht</h2><p>Bron- en inwerkingtredingsgegevens uit de officiële tabel van wetten.nl.</p></div>${overview.overview_url?`<a href="${esc(overview.overview_url)}" target="_blank" rel="noopener noreferrer">Open op wetten.nl ↗</a>`:''}</div><div class="officialChangeTableWrap"><table class="officialChangeTable"><thead><tr><th rowspan="2">Datum van inwerkingtreding</th><th rowspan="2">Terugwerkende kracht</th><th rowspan="2">Betreft</th><th colspan="3">Ontstaansbron</th><th colspan="2">Inwerkingtreding</th><th rowspan="2">Opmerking</th></tr><tr><th>Ondertekening</th><th>Bekendmaking</th><th>Kamerstukken</th><th>Ondertekening</th><th>Bekendmaking</th></tr></thead><tbody>${rows.map(entry=>`<tr><td>${esc(date(entry.effective_date)||'—')}</td><td>${esc(date(entry.retroactive_date)||'—')}</td><td>${esc(entry.subject||'—')}</td><td>${esc(date(entry.source_signed_date)||'—')}</td><td>${publication(entry.source_publication)}</td><td>${publication(entry.parliamentary_documents)}</td><td>${esc(date(entry.entry_signed_date)||'—')}</td><td>${publication(entry.entry_publication)}</td><td>${esc(entry.note||'—')}</td></tr>`).join('')}</tbody></table></div></section>`}
async function load(){
  if(!reg||!article){title.textContent='Artikelhistorie niet beschikbaar';subtitle.textContent='De regeling of het artikel ontbreekt in de link.';content.innerHTML='<div class="historyEmpty">Open de historie vanuit een artikel in Omgevingswet Zoeker.</div>';return}
  title.textContent=`Historie van artikel ${article}`;
  subtitle.textContent=`${reg.name} — alleen officiële wijzigingsmomenten.`;
  try{
    const [response,sourceResponse]=await Promise.all([fetch('data/article_history.json',{cache:'no-store'}),fetch('data/article_change_sources.json',{cache:'no-store'})]);
    if(!response.ok)throw new Error('historiebestand ontbreekt');
    const data=await response.json(),sources=sourceResponse.ok?await sourceResponse.json():{},key=`${regId}:${article.toLowerCase()}`,record=data.articles?.[key];
    if(!record||record.verification!=='official_text_comparison')throw new Error('geen geverifieerde gegevens voor dit artikel');
    const changes=Number(record.modification_count),entries=Array.isArray(record.entries)?record.entries:[];
    const overview=sourceOverview(sources,key),summary=changes?`${changes} geverifieerde ${changes===1?'wijziging':'wijzigingen'}`:'Geen latere geverifieerde tekstwijzigingen';
    content.innerHTML=`<div class="historySummary"><strong>${summary}</strong> op basis van officiële tekstversies van wetten.nl.</div>${sourceRows(overview)}<details class="historyVerification"><summary>Controle van de actuele artikeltekst</summary><div class="historyList">${entries.map(row).join('')||'<p class="historySource">De actuele tekst is gecontroleerd tegen de oorspronkelijke officiële regeling.</p>'}</div><p class="historySource">De vergelijking gebruikt uitsluitend officiële tekstversies op <a href="${esc(officialUrl(record))}" target="_blank" rel="noopener noreferrer">wetten.nl ↗</a>.</p></details>`;
  }catch(_){
    content.innerHTML=`<div class="historyEmpty">Voor dit artikel is nog geen geverifieerde historische tekstvergelijking beschikbaar. <a href="${esc(officialUrl())}" target="_blank" rel="noopener noreferrer">Open de officiële informatie op wetten.nl ↗</a>.</div>`;
  }
}
load();
})();
