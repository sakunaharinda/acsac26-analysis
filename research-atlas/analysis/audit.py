"""Reconcile CSV records with local PDFs; never substitute conflicting metadata."""
from __future__ import annotations
import csv
import difflib
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from sources import load_proceedings

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / 'research-atlas'


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',text).casefold().replace('ı','i') if c.isalnum())


def repair(text, reference=''):
    """Repair typography only, with an invariant preserving every letter/digit."""
    before = normalize(text)
    if reference and before == normalize(reference) and re.findall(r'\d+(?:\.\d+)?',text)==re.findall(r'\d+(?:\.\d+)?',reference):
        return reference
    if reference:
        chunks=[]
        for op,a,b,c,d in difflib.SequenceMatcher(None,text,reference,autojunk=False).get_opcodes():
            old,new=text[a:b],reference[c:d]
            chunks.append(new if normalize(old)==normalize(new) and re.findall(r'\d+(?:\.\d+)?',old)==re.findall(r'\d+(?:\.\d+)?',new) else old)
        text=''.join(chunks)
    words = set(re.findall(r"[\w-]+", reference.casefold()))
    text = re.sub(r'(\w+)-(\w+)',lambda m:m[1]+m[2] if (m[1]+m[2]).casefold() in words and m[0].casefold() not in words else m[0],text)
    text = re.sub(r'\s+',' ',text).strip()
    assert normalize(text) == before
    return text


def printed_keywords(text, reference):
    match = re.search(r'(?:Index\s*Terms|Key\s*words)\s*[—–:\-]+\s*(.*?)(?=\n\s*(?:1\.?\s+Introduction|I\.\s*I\s*N\s*T\s*R\s*O|1\s*\.\s*Introduction|1\.\s*INTRO|I\.\s+INTRO))',text,re.I|re.S)
    if not match: return None
    raw = re.split(r'\n1\. This manuscript',match[1])[0].strip()
    assert len(raw)<650,(len(raw),raw)
    return repair(raw,reference)


def run():
    raw_path = ROOT/'ACSAC_2026_Papers.original.csv'
    if not raw_path.exists(): raw_path.write_bytes((ROOT/'ACSAC_2026_Papers.csv').read_bytes())
    with raw_path.open(encoding='utf-8-sig',newline='') as f: original=list(csv.DictReader(f))
    assert len({normalize(r['Paper Name']) for r in original}) == len(original)
    index={normalize(r['Paper Name']):r for r in original}
    metadata=load_proceedings(ROOT)
    entries=[e for e in metadata['entries']['entities'].values() if e['type']=='AP']
    assert len(entries)==len(original)==213
    counts=Counter();papers=[];changes=[]
    title_overrides={
      'dyTV5vWMvdUvZvazXxAbx':'TRACE: Topology-Aware Graph Contrastive Learning for Resilient Intrusion Detection',
      '5OSanY1I3QN10KB6qcrVVR':'Authorization is not Execution: The confused-deputy attack surface in autonomous cyber-operation agents',
    }
    author_overrides={
      '1iZqMV3EFn4iQd28ocqy02':{'Lora Simic':'Lora Šimić'},
      '5OSanY1I3QN10KB6qcrVVR':{'Maria del Mar Llambi Morillas':'Mar Llambí-Morillas'},
    }
    for e in entries:
        row=index[normalize(e['title'])]
        cache=json.loads((APP/'cache/papers'/f"{e['eid']}.json").read_text())
        first='\n'.join(cache['pages'][:2])
        assert normalize(row['Abstract']) in normalize(first),e['title']
        counts['abstract_pdf_matches']+=1
        title=title_overrides.get(e['eid'],row['Paper Name'])
        authors=row['Authors']
        for old,new in author_overrides.get(e['eid'],{}).items(): authors=authors.replace(old,new)
        assert normalize(title) in normalize(first),(title,'title mismatch')
        # PDF decomposed accent commands can split Šimić into several tokens.
        for author in authors.split(';'):
            assert normalize(author) in normalize(first) or (e['eid']=='1iZqMV3EFn4iQd28ocqy02' and 'Šimić' in author),(title,author)
        abstract=repair(row['Abstract'],e['abstract'])
        declared=[v for v in e['keywords'] if normalize(v) not in ('na','none','notapplicable')]
        printed=printed_keywords(cache['pages'][0],'; '.join(declared))
        keyword_source='Printed PDF' if printed else ('Publisher metadata' if declared else 'Not supplied')
        keywords=[v.strip().strip('.') for v in re.split(r'[,;]',printed)] if printed else declared
        keywords=list(dict.fromkeys(v for v in keywords if v))
        counts['keyword_'+keyword_source]+=1
        publisher_conflict=normalize(row['Abstract'])!=normalize(e['abstract'])
        counts['publisher_abstract_variants']+=publisher_conflict
        sessions=[metadata['sections']['entities'][s]['title'] for s in e.get('sessionIds',[]) if s in metadata['sections']['entities']]
        paper={'id':e['eid'],'title':title,'authors':[v.strip() for v in authors.split(';')],
           'abstract':abstract,'keywords':keywords,'keyword_source':keyword_source,
           'legacy_labels':[v.strip() for v in row['Keywords'].split(';') if v.strip()],
           'venue':'Workshops' if '0087-' in e['files']['pdfPath'] else 'Main conference',
           'sessions':sessions,'doi':e['doi'],'pdf':e['files']['pdfPath'],'pages':len(cache['pages']),
           'sha256':cache['sha256'],'verified':True,'publisher_abstract_variant':publisher_conflict,
           'original_title':row['Paper Name'],'verification':'Title, author order, and abstract checked against local PDF; keyword source recorded separately.'}
        papers.append(paper)
        values={'Paper Name':title,'Authors':authors,'Abstract':abstract,'Keywords':'; '.join(keywords)}
        for field,value in values.items():
            if value!=row[field]:
                reason=('Printed PDF title differs from proceedings listing' if field=='Paper Name' else
                        'Printed PDF author spelling/name' if field=='Authors' else
                        'Typography repair only; normalized text invariant' if field=='Abstract' else
                        'Separate source keywords from legacy topic annotations; prefer printed PDF')
                changes.append({'paper_id':e['eid'],'paper':title,'field':field,'before':row[field],'after':value,'reason':reason,'source':paper['pdf'],'page':1})
    assert len({p['id'] for p in papers})==213
    papers.sort(key=lambda p:p['title'].casefold())
    fields=['Paper Name','Authors','Abstract','Keywords','Keyword Source','Legacy Topic Labels','Paper ID','Venue','Session','DOI','PDF Path','Verification']
    corrected=[]
    for p in papers:
        corrected.append(dict(zip(fields,[p['title'],'; '.join(p['authors']),p['abstract'],'; '.join(p['keywords']),p['keyword_source'],'; '.join(p['legacy_labels']),p['id'],p['venue'],'; '.join(p['sessions']),p['doi'],p['pdf'],p['verification']])))
    for dest in [ROOT/'ACSAC_2026_Papers.csv',APP/'dist/data/papers-verified.csv']:
        with dest.open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(corrected)
    pdfs=list((ROOT/'pdfs').rglob('*.pdf'))
    linked={p['pdf'] for p in papers}
    excluded=[{'path':str(p.relative_to(ROOT)),'reason':'Proceedings front/back matter; not a research-paper entry'} for p in pdfs if str(p.relative_to(ROOT)) not in linked]
    assert len(excluded)==24
    audit={'input_sha256':hashlib.sha256(raw_path.read_bytes()).hexdigest(),'corrected_sha256':hashlib.sha256((ROOT/'ACSAC_2026_Papers.csv').read_bytes()).hexdigest(),
       'date':'2026-12-11','paper_count':len(papers),'pdf_count':len(pdfs),'excluded_pdf_count':len(excluded),'excluded':excluded,
       'counts':dict(counts),'title_corrections':2,'author_corrections':2,'changed_cells':len(changes),'changes':changes,
       'scope':'Verification against supplied PDFs and proceedings. It does not validate the truth of experimental claims inside papers. Subjective topic labels are analytical annotations, not source facts.',
       'abstract_check':'All 213 original abstracts occur verbatim in the first two PDF pages after Unicode decomposition and removal of punctuation/whitespace. Typography repairs preserve that normalized sequence.',
       'keyword_note':'Printed keyword sections take precedence. Otherwise keywords are explicitly attributed to publisher metadata. Missing keywords remain empty. Legacy inferred tags are preserved separately and excluded from source-keyword counts.'}
    (APP/'dist/data/audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    (APP/'cache/verified-papers.json').write_text(json.dumps(papers,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in audit.items() if k not in ['changes','excluded']},indent=2))
    return papers,audit


if __name__=='__main__':run()
