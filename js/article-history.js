'use strict';
(() => {
const REGS=Object.fromEntries((globalThis.OWZ_CONFIG?.regulations||[]).map(regulation=>[regulation.id,regulation]));
const esc=value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const date=value=>/^\d{4}-\d{2}-\d{2}$/.test(String(value||''))?String(value).split('-').reverse().join('-'):String(value||'onbekend');
const params=new URLSearchParams(location.search),regId=String(params.get('regeling')||'').toUpperCase(),article=String(params.get('artikel')||'').trim(),reg=REGS[regId];
const title=document.getElementById('historyTitle'),subtitle=document.getElementById('historySubtitle'),content=document.getElementById('historyContent');
function officialUrl(record){return record?.official_url||`https://wetten.overheid.nl/${reg.bwb}/informatie`}
function row(entry){const source=entry.source_url?`<a href="${esc(entry.source_url)}" target="_blank" rel="noopener noreferrer">${esc(entry.source||'Officiële bekendmaking')} ↗</a>`:esc(entry.source||'Officiële bron');const compared=entry.from_version?`<p>Vergeleken met officiële versie: ${esc(date(entry.from_version))}</p>`:'';return `<article class="historyItemCard"><h2>${esc(date(entry.effective_date))} — ${esc(entry.subject||'Officiële versie')}</h2>${compared}${entry.published_date?`<p>Bekendgemaakt: ${esc(date(entry.published_date))}</p>`:''}${entry.signed_date?`<p>Ondertekend: ${esc(date(entry.signed_date))}</p>`:''}<p class="historySource">${source}</p></article>`}
async function load(){
  if(!reg||!article){title.textContent='Artikelhistorie niet beschikbaar';subtitle.textContent='De regeling of het artikel ontbreekt in de link.';content.innerHTML='<div class="historyEmpty">Open de historie vanuit een artikel in Omgevingswet Zoeker.</div>';return}
  title.textContent=`Historie van artikel ${article}`;
  subtitle.textContent=`${reg.name} — alleen officiële wijzigingsmomenten.`;
  try{
    const response=await fetch('data/article_history.json',{cache:'no-store'});
    if(!response.ok)throw new Error('historiebestand ontbreekt');
    const data=await response.json(),record=data.articles?.[`${regId}:${article.toLowerCase()}`];
    if(!record||record.verification!=='official_text_comparison')throw new Error('geen geverifieerde gegevens voor dit artikel');
    const changes=Number(record.modification_count),entries=Array.isArray(record.entries)?record.entries:[];
    content.innerHTML=`<div class="historySummary"><strong>${changes} geverifieerde ${changes===1?'wijziging':'wijzigingen'}</strong> op basis van officiële tekstversies van wetten.nl.</div><div class="historyList">${entries.map(row).join('')||'<div class="historyEmpty">Voor dit artikel is nog geen geverifieerde historische tekstvergelijking beschikbaar.</div>'}</div><p class="historySource">De vergelijking gebruikt uitsluitend officiële tekstversies op <a href="${esc(officialUrl(record))}" target="_blank" rel="noopener noreferrer">wetten.nl ↗</a>.</p>`;
  }catch(_){
    content.innerHTML=`<div class="historyEmpty">Voor dit artikel is nog geen geverifieerde historische tekstvergelijking beschikbaar. <a href="${esc(officialUrl())}" target="_blank" rel="noopener noreferrer">Open de officiële informatie op wetten.nl ↗</a>.</div>`;
  }
}
load();
})();
