"""Cache page-indexed PDF text for validation and evidence review."""
import concurrent.futures
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'research-atlas/cache/papers'


def extract(entry):
    target = CACHE / (entry['eid'] + '.json')
    source = ROOT / entry['files']['pdfPath']
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if target.exists() and json.loads(target.read_text()).get('sha256') == digest:
        return entry['eid'], 'cached'
    try:
        try:
            import pymupdf
            with pymupdf.open(source) as document:
                pages = [p.get_text(sort=True) for p in document]
            engine = 'PyMuPDF'
        except ImportError:
            from pypdf import PdfReader
            pages = [p.extract_text() or '' for p in PdfReader(source).pages]
            engine = 'pypdf'
        target.write_text(json.dumps({'id':entry['eid'],'title':entry['title'],
            'path':entry['files']['pdfPath'],'sha256':digest,'engine':engine,'pages':pages},ensure_ascii=False))
        return entry['eid'], len(pages)
    except Exception as error:
        return entry['eid'], str(error)


if __name__ == '__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    data=json.loads((ROOT/'research-atlas/cache/proceedings.json').read_text())
    entries=[e for e in data['entries']['entities'].values() if e['type']=='AP']
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        for i,result in enumerate(pool.map(extract,entries),1):
            if i%20==0 or not isinstance(result[1],int): print(i,result,flush=True)
    print('Extracted',len(entries),'papers',flush=True)
