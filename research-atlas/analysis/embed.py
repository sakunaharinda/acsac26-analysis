"""Download one open embedding model and cache document embeddings locally."""
import hashlib
import json
import os
from pathlib import Path

APP=Path(__file__).resolve().parents[1]
os.environ.setdefault('HF_HOME',str(APP/'cache/huggingface'))
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
os.environ.setdefault('MPLCONFIGDIR',str(APP/'cache/matplotlib'))


def run():
    import numpy as np
    from sentence_transformers import SentenceTransformer
    papers=json.loads((APP/'cache/verified-papers.json').read_text())
    docs=[p['title']+'. '+p['abstract'] for p in papers]
    fingerprint=hashlib.sha256(json.dumps(docs).encode()).hexdigest()
    path=APP/'cache/embeddings.npy';meta=APP/'cache/embeddings.json'
    if path.exists() and meta.exists() and json.loads(meta.read_text())['input_sha256']==fingerprint:
        return np.load(path)
    model=SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',device='cpu')
    # Token chunks avoid silently truncating longer abstracts.
    chunks=[];owners=[]
    for i,doc in enumerate(docs):
        tokens=model.tokenizer.encode(doc,add_special_tokens=False)
        for j in range(0,len(tokens),200):
            chunks.append(model.tokenizer.decode(tokens[j:j+220]));owners.append(i)
    vectors=model.encode(chunks,batch_size=32,show_progress_bar=True,normalize_embeddings=True)
    embeddings=np.array([vectors[np.array(owners)==i].mean(axis=0) for i in range(len(docs))])
    embeddings/=np.linalg.norm(embeddings,axis=1,keepdims=True)
    np.save(path,embeddings)
    meta.write_text(json.dumps({'model':'sentence-transformers/all-MiniLM-L6-v2','input_sha256':fingerprint,'dimension':embeddings.shape[1],'chunk_tokens':220,'stride_tokens':200,'pooling':'mean of normalized chunk embeddings; L2 normalization','model_revision':getattr(model[0].auto_model.config,'_commit_hash',None)},indent=2))
    print('Saved embeddings',embeddings.shape,flush=True)
    return embeddings


if __name__=='__main__':run()
