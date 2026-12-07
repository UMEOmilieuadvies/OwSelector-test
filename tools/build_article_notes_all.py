#!/usr/bin/env python3
"""Bouw artikelgewijze toelichtingen uit de oorspronkelijke officiële NvT's."""
from __future__ import annotations
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
import json,re,xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]; SOURCE=ROOT/'data'/'source'; OUT=ROOT/'data'/'article_notes.json'; APPENDIX_INDEX=ROOT/'data'/'appendix_notes_index.json'; CATALOG=ROOT/'nvt_catalog.json'; TOC=ROOT/'data'/'nvt'/'toc.json'
ARTICLE=re.compile(r'^Artikel\s+([0-9]+(?:\.[0-9]+)*[a-z]?)\b',re.I)
APPENDIX=re.compile(r'^Bijlage(?:\s+([IVXLCDM]+[a-z]*))?\b',re.I)
ARTICLE_IN_APPENDIX=re.compile(r'\bartikelen?\s+(.+?)(?:\s+van\s+(?:dit\s+)?(?:besluit|deze\s+wet)|\s*\(|$)',re.I)
ARTICLE_NUMBER=re.compile(r'\b\d+(?:\.\d+)+[a-z]?\b',re.I)
def appendix_key(value):
 value=' '.join(str(value or '').split());match=APPENDIX.match(value)
 return (match.group(1) if match and match.group(1) else 'bijlage').lower()
def local(e):return e.tag.rsplit('}',1)[-1]
def text(e):return ' '.join(''.join(e.itertext()).split())
class Parser(HTMLParser):
 def __init__(self,whole_document=False):super().__init__(convert_charrefs=True);self.tag=None;self.buf=[];self.note=whole_document;self.current=None;self.parts=defaultdict(list);self.heading_anchor='';self.anchors={};self.headings=defaultdict(list)
 def handle_starttag(self,t,a):
  if re.fullmatch(r'h[1-6]',t) or (t=='p' and 'tussenkop' in dict(a).get('class','')):self.tag=t;self.buf=[];self.heading_anchor=''
  elif self.tag and t=='a':self.heading_anchor=dict(a).get('id','') or self.heading_anchor
  elif self.current and t in {'p','li','br'}:self.parts[self.current].append('\n')
 def handle_data(self,d):
  if not self.note and re.search(r'artikelsgewij(?:ze|s)(?:\s+toelichting)?',d,re.I):
   self.note=True;return
  if self.tag:self.buf.append(d)
  elif self.current:self.parts[self.current].append(d)
 def handle_endtag(self,t):
  if t==self.tag:
   h=' '.join(''.join(self.buf).split());self.tag=None
   if not self.note:return
   if self.note:
    m=ARTICLE.match(h)
    if m:self.current=m.group(1);self.anchors[self.current]=self.heading_anchor;self.headings[self.current].append(h);self.parts[self.current].append(h+'\n')
    else:
     m=APPENDIX.match(h)
     if m:self.current='appendix:'+appendix_key(h);self.anchors[self.current]=self.heading_anchor;self.headings[self.current].append(h);self.parts[self.current].append(h+'\n')
     # Een paragraafkop markeert het einde van de toelichting bij het vorige
     # artikel. Hij mag niet als losse slotregel aan dat artikel blijven hangen.
     elif re.match(r'^(?:§|Afdeling\b|Hoofdstuk\b)',h,re.I):self.current=None
     elif self.current and h:self.headings[self.current].append(h);self.parts[self.current].append(h+'\n')
  elif self.current and t in {'p','li'}:self.parts[self.current].append('\n')
 def result(self):
  out={}
  for k,v in self.parts.items():
   lines=[]
   for x in ''.join(v).splitlines():
    x=' '.join(x.split())
    if x and (not lines or lines[-1]!=x):lines.append(x)
   if len(lines)>1:out[k]='\n'.join(lines)
  return out
def articles(xml):
 root=ET.parse(xml).getroot();out=[];paragraph=''
 for e in root.iter():
  if local(e)=='paragraaf':paragraph=e.attrib.get('label','')
  if local(e)!='artikel':continue
  label=e.attrib.get('label','');n=label.removeprefix('Artikel ')
  if n:out.append((n,label,paragraph))
 return out
def appendices(xml):
 root=ET.parse(xml).getroot();out=[]
 for e in root.iter():
  if local(e)!='bijlage':continue
  label=' '.join(e.attrib.get('label','').split()) or 'Bijlage';title=text(e)
  match=ARTICLE_IN_APPENDIX.search(title);refs=ARTICLE_NUMBER.findall(match.group(1)) if match else []
  out.append((appendix_key(label),label,refs))
 return out
def catalog_regulations():
 catalog=json.loads(CATALOG.read_text(encoding='utf8'))
 regulations={};source_files=set()
 for item in catalog['regulations']:
  reg=item.get('id','');source_file=item.get('source_xml','');original=[doc for doc in item.get('documents',[]) if not doc.get('kind')]
  if not reg or reg in regulations:raise RuntimeError('NvT-catalogus bevat een ontbrekende of dubbele regelingcode.')
  if not source_file or source_file in source_files:raise RuntimeError(f'{reg}: bron-XML ontbreekt of is dubbel.')
  if len(original)!=1:raise RuntimeError(f'{reg}: precies één oorspronkelijke NvT is verplicht.')
  if not (SOURCE/source_file).is_file():raise RuntimeError(f'{reg}: actuele bron-XML ontbreekt: {source_file}.')
  source_files.add(source_file);regulations[reg]={'source_xml':source_file,'original':original[0],'amendments':[doc for doc in item['documents'] if doc.get('kind')=='amendment']}
 return regulations
def with_anchor(url,anchor):
 return f"{url}#{anchor}" if anchor else url
def source_key(url):
 match=re.search(r'/(stb-\d{4}-\d+)\.html',str(url),re.I)
 return match.group(1).lower() if match else ''
def first_article(text):
 match=re.search(r'^Artikel\s+([0-9]+(?:\.[0-9]+)*[a-z]?)\b',str(text),re.I|re.M)
 return match.group(1) if match else ''
def enrich_note(note,anchors_by_source):
 item=dict(note);url=str(item.get('url',''));anchor=''
 article=first_article(item.get('text',''))
 if article:anchor=anchors_by_source.get(source_key(url),{}).get(article,'')
 if anchor:
  item['url']=with_anchor(url,anchor);item['source_anchor']=anchor;item['source_location_status']='exact'
 else:item['source_location_status']='publication'
 return item

def note_sort_key(note,priorities):
 """Verplaats alleen expliciet gemarkeerde actuele wijzigingsbronnen."""
 return -priorities.get(str(note.get('source','')),0)
def main():
 regulations=catalog_regulations();all_data={};appendix_index={'regulations':{}};anchors_by_source={};toc=json.loads(TOC.read_text(encoding='utf8')) if TOC.exists() else {}
 for reg,definition in regulations.items():
  xml,name,document=definition['source_xml'],definition['original']['file'],definition['original'];p=Parser(reg in {'OW','OR'});p.feed((ROOT/'data'/'nvt'/name).read_text(encoding='utf8',errors='replace'));notes=p.result();anchors_by_source[source_key(document['url'])]=p.anchors
  appendix_parser=Parser();appendix_parser.feed((ROOT/'data'/'nvt'/name).read_text(encoding='utf8',errors='replace'));appendix_notes=appendix_parser.result()
  article_data={n:{'label':label,'paragraph':paragraph,'source':'Oorspronkelijke nota van toelichting','notes':([{'source':'Oorspronkelijke nota van toelichting','url':with_anchor(document['url'],p.anchors.get(n,'')),'source_anchor':p.anchors.get(n,''),'source_location_status':'exact' if p.anchors.get(n,'') else 'publication','source_headings':p.headings.get(n,[]),'text':notes[n],'shared_for':[]} ] if n in notes else [])} for n,label,paragraph in articles(SOURCE/xml)}
  # Een bijlage mag alleen toelichting van een aanwijzend artikel erven als
  # de officiële bron zelf een NvT-inhoudsopgave bevat. Zonder die bronlaag
  # ontstaat anders een schijntoelichting, zoals bij OR Bijlage I.
  toc_record=toc.get(name,{})
  allow_linked_appendix_notes=bool(toc_record.get('note_anchor') and toc_record.get('items'))
  appendix_data={}
  for key,label,refs in appendices(SOURCE/xml):
   # Ook een als bijlage gelezen kop is pas bruikbaar wanneer deze uit een
   # aantoonbare NvT-inhoudsopgave afkomstig is.
   direct=appendix_notes.get('appendix:'+key,'') if allow_linked_appendix_notes else ''
   linked=[]
   if not direct and allow_linked_appendix_notes:
    for article in refs:
     for note in article_data.get(article,{}).get('notes',[]):linked.append({**note,'applies_via_article':'Artikel '+article})
   anchor=appendix_parser.anchors.get('appendix:'+key,'')
   appendix_data[key]={'label':label,'source':'Oorspronkelijke nota van toelichting','notes':([{'source':'Oorspronkelijke nota van toelichting','url':with_anchor(document['url'],anchor),'source_anchor':anchor,'source_location_status':'exact' if anchor else 'publication','source_headings':appendix_parser.headings.get('appendix:'+key,[]),'text':direct,'shared_for':[],'scope':'bijlage'}] if direct else linked)}
  article_data['appendices']=appendix_data;all_data[reg]=article_data
  appendix_index['regulations'][reg]={key:bool(record['notes']) for key,record in appendix_data.items()}
 # BAL hoofdstuk 4 is afzonderlijk gecontroleerd en bevat ook relevante wijzigingsbronnen.
 overlay=json.loads((ROOT/'data'/'article_notes_bal_chapter4.json').read_text(encoding='utf8'))['articles']
 for record in overlay.values():record['notes']=[enrich_note(note,anchors_by_source) for note in record.get('notes',[])]
 all_data['BAL'].update(overlay)
 # Aanvullende officiële wijzigingsnota's komen uitsluitend uit de catalogus.
 # Een achtergebleven of ongeregistreerd bronbestand is een bouwfout: dat mag
 # nooit stilzwijgend alsnog op de openbare NvT-pagina verschijnen.
 for reg,definition in regulations.items():
  amendment_file=ROOT/'data'/f'article_notes_{reg.lower()}_amendments.json'
  expected_sources=definition['amendments']
  if not expected_sources:
   if amendment_file.exists():raise RuntimeError(f'{amendment_file.name}: bronbestand zonder catalogusbron.')
   continue
  if not amendment_file.exists():raise RuntimeError(f'{amendment_file.name}: catalogusbron is niet gebouwd.')
  amendment_data=json.loads(amendment_file.read_text(encoding='utf8'))
  if amendment_data.get('regulation')!=reg:raise RuntimeError(f'{amendment_file.name}: regelingcode klopt niet.')
  if amendment_data.get('sources')!=expected_sources:raise RuntimeError(f'{amendment_file.name}: bronmanifest wijkt af van de catalogus.')
  for number,notes in amendment_data.get('articles',{}).items():
   record=all_data[reg].get(number)
   if record is None:raise RuntimeError(f'{amendment_file.name}: doelartikel {number} is niet actueel.')
   present={(note.get('source'),note.get('text')) for note in record.get('notes',[])}
   record.setdefault('notes',[]).extend(note for note in notes if (note.get('source'),note.get('text')) not in present)
  # Een bron kan expliciet als actueel worden gemarkeerd. Alleen dan komt zij
  # boven bestaande toelichtingen te staan; alle andere pagina's blijven intact.
  priorities={item.get('publication',''):int(item.get('display_order',0)) for item in amendment_data.get('sources',[])}
  for record in all_data[reg].values():
   if isinstance(record,dict) and isinstance(record.get('notes'),list) and any(priorities.get(str(note.get('source','')),0) for note in record['notes']):
    record['notes'].sort(key=lambda note:note_sort_key(note,priorities))
 OUT.write_text(json.dumps({'regulations':all_data},ensure_ascii=False),encoding='utf8')
 APPENDIX_INDEX.write_text(json.dumps(appendix_index,ensure_ascii=False),encoding='utf8')
 print('Geschreven:',OUT);print(', '.join(f'{k}: {len(v)}' for k,v in all_data.items()))
if __name__=='__main__':main()
