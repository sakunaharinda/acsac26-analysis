"""Reproducible topic analysis, independent from the web interface.

Run from the proceedings directory: .venv/bin/python research-atlas/analysis/pipeline.py
No API keys or hosted inference are used. First embedding run downloads MiniLM.
"""
from __future__ import annotations
import os
from pathlib import Path
APP=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(APP/'cache/matplotlib'))
os.environ.setdefault('NUMBA_CACHE_DIR',str(APP/'cache/numba'))
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
import csv
import hashlib
import importlib.metadata
import json
import re
from collections import Counter
import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import CountVectorizer,TfidfVectorizer,ENGLISH_STOP_WORDS
from sklearn.metrics import silhouette_score,adjusted_rand_score
from sklearn.preprocessing import normalize as l2
from scipy.cluster.hierarchy import linkage,to_tree
from scipy.spatial.distance import pdist
from audit import run as audit
from embed import run as embed

CONCEPTS={
 'LLMs':r'\b(?:llms?|large language models?)\b',
 'Agentic systems':r'\b(?:agentic|llm agents?|multi-agent|autonomous agents?|computer-use agents?)\b',
 'Privacy':r'\b(?:privacy|private information|deanonymi[sz]|anonymi[sz]|membership inference)\w*',
 'Intrusion detection':r'\b(?:intrusion detection|anomaly detection|intrusion detectors?)\b',
 'Access control & authorization':r'\b(?:access control|authori[sz]ation|permissions?|least privilege|capabilit(?:y|ies)-based)\b',
 'Vulnerability discovery':r'\b(?:vulnerabilit(?:y|ies)|zero-day|fuzzing|fuzzers?)\b',
 'Prompt injection':r'\b(?:prompt[- ]injection|instruction[- ]injection)\b',
 'Cyber-physical systems':r'\b(?:cyber-physical|industrial control|operational technology|robotic|robotics|robot|power grid|medical devices?)\b',
 'Security evaluation':r'\b(?:benchmarks?|testbeds?|evaluation framework|reproducib\w*|artifact audit)\b',
 'Provenance & evidence':r'\b(?:provenance|causal|evidence-grounded|evidence verification|evidence ledger)\b',
 'Tool use & MCP':r'\b(?:mcp|model context protocol|tool calls?|tool-use|tool-using|tool poisoning)\b',
 'Multi-agent coordination':r'\b(?:multi-agent|multiagent|agent-to-agent|agent2agent|inter-agent)\b',
 'Network security':r'\b(?:network security|network traffic|network intrusion|network protocol|5g|wireless|cellular)\b',
 'Malware & ransomware':r'\b(?:malware|ransomware|malicious software)\b',
 'Cryptography':r'\b(?:cryptograph\w*|zero-knowledge|post-quantum|encryption|encrypted|attestation)\b',
 'Hardware & execution isolation':r'\b(?:hardware|hypervisor|trusted execution|confidential computing|confidential vm|side-channel|speculative execution|secure enclave)\b',
 'Healthcare & biology':r'\b(?:healthcare|health care|medical|patient|biosecurity|cyberbiosecurity|genomic|genome)\b',
 'Federated learning':r'\b(?:federated learning|federated fine-tuning|distributed learning)\b',
 'Memory & retrieval':r'\b(?:persistent state|agent memory|memory poisoning|retrieval|rag|persistent memory)\b',
 'Skills & supply chains':r'\b(?:agent skills?|supply[- ]chain|dependencies|dependency|skill\.md)\b',
 'Governance & human oversight':r'\b(?:governance|human oversight|human approval|accountability|ai-use policies|rules.of.engagement)\b',
 'Recovery & revocation':r'\b(?:recovery|revocation|revoked|rollback|post-compromise)\b',
 'Backdoors & poisoning':r'\b(?:backdoors?|poisoning|poisoned)\b',
 'Web & browser security':r'\b(?:browser|web tracking|websites?|web extensions?|phishing)\b',
 'Threat intelligence':r'\b(?:threat intelligence|cybercrime|telegram|threat hunting)\b',
 'Software analysis':r'\b(?:static analysis|program analysis|taint|code property graph|binary analysis|control-flow integrity)\b',
 'Reinforcement learning':r'\b(?:reinforcement learning|reinforcement-learning|deep rl|contextual bandit)\b',
 'Detection & monitoring':r'\b(?:runtime monitoring|guardrails?|anomaly detection|security detectors?|trace auditing)\b'
}
EXCLUDE={'3vpBy2atwQ4ul6mATnaMef','3HwCWLxRtPNyepLJwXSfFT','3NAc0n4BzWygEPjtoSuJSp','5Z8f8oG6kZGdZLfqz004yX','4Z6vhe0yhUCgt6BlLL3rCp','3CdNdEsVHasU1Xm4bvSrS','4ICrx0WyfEjgoE6Zr1p2JJ'}
OTHER={'6bk9hlljSSh0M84FcVsNxr','446dXV6HcyNENkm50kQkaQ','31Z8MX9T9nnqrQRHHqk35G','2ucjRYDJyU4BWMlIjNAaaU','43JxgkgZGLLO9gppHouYMm','77PLHqV7PXq5mQoQZTRAho','OMRl3lOpSffkmYovmVbJn'}
APPLICATION={'rdcI5TPcyVbVdvgrQREs2','5F63UicuxE1BjCMEgZXy0u','5oyMkGbLZFYBRUQGlI62MZ','JuImhQBDe6xc0rmdoaST3','7zIRr4KXIaaBsn24oYEDiQ','3Os0Xs0XVw9c7pmy4Q5iCv','4lyzzmnslVxIGKx4eCehZT','VTB56cvZjO9btot9E3V1f','4Mo73u0ui1fEZ1hRIOkFpb','6oFxB4MqrXLESuQtlbNxqa','7cIxVYlE5HR76Y7wwgijQt','6AoLFsAbUkzV9Nt5Oi823Z'}
BOTH={'16CH7c7r9BqpEFgkjz9Pis','3J2Kc84zYOIZR32FBF96Ce','4QJ6CFUi340A4FzWU8BDl5','1oxA5QFjOEmZLynbqOkeu1','5OSanY1I3QN10KB6qcrVVR'}
SYNONYMS={'llm':'large language models','llms':'large language models','large language model':'large language models','ai agents':'agentic ai','ai agent':'agentic ai','llm agents':'agentic ai','llm agent':'agentic ai','agent security':'agentic ai security','multi-agent system':'multi-agent systems','mas':'multi-agent systems','model context protocol':'mcp','prompt-injection':'prompt injection','cyber security':'cybersecurity','ml':'machine learning','ai':'artificial intelligence','cyber-physical system':'cyber-physical systems'}
STOP=sorted(set(ENGLISH_STOP_WORDS)|{'paper','papers','approach','propose','proposed','results','using','based','study','framework','method','methods','systems','system','security','novel','evaluation','evaluated','evaluate','demonstrate','demonstrates','introduce','introduces','show','shows','work','research','existing','new','across','including','different','provides','provide','performance','analysis','data','model','models','used','use','high','real','world'})
THEME_LABELS={
 0:'ML robustness, privacy & generative models',1:'Agentic AI security & governance',
 2:'Connected devices, healthcare & physical systems',3:'Wireless, location & protocol security',
 4:'Hardware trust, cryptography & secure execution',5:'Detection, defense & threat intelligence',
 6:'Software vulnerabilities, malware & repair',7:'Human factors, phishing & research ethics',
 8:'Evidence integrity, evaluation & recovery',9:'Web privacy & browser security'
}


def canonical(keyword):
    word=re.sub(r'\s+',' ',keyword.casefold()).strip(' .')
    return SYNONYMS.get(word,word)


def annotate(p):
    text=p['title']+' '+p['abstract']
    p['concepts']=[];p['concept_evidence']={}
    for label,pattern in CONCEPTS.items():
        m=re.search(pattern,text,re.I)
        if m:
            p['concepts'].append(label);p['concept_evidence'][label]=text[max(0,m.start()-55):m.end()+80]
    candidate=bool(re.search(r'\bagents?\b|agentic|multi.agent',text,re.I)) or 'Agentic AI security' in p['legacy_labels']
    p['agentic']=candidate and p['id'] not in EXCLUDE and p['id'] not in OTHER
    p['agent_kind']='LLM-agent research' if p['agentic'] else ('Other autonomous systems' if p['id'] in OTHER else 'Outside agentic cohort')
    p['security_role']=('Agents for cybersecurity' if p['id'] in APPLICATION else 'Both' if p['id'] in BOTH else 'Security of agents') if p['agentic'] else ('Other autonomous security' if p['id'] in OTHER else 'Outside cohort')
    p['agent_security']=p['agentic'] and p['security_role'] in ('Security of agents','Both')
    p['classification_note']='Analyst-coded scope from title/abstract with targeted full-paper review; broad mentions alone do not establish an agent implementation.'
    p['normalized_keywords']=sorted({canonical(k) for k in p['keywords']})
    return p


def phrase_labels(docs,labels):
    vec=TfidfVectorizer(stop_words=STOP,ngram_range=(1,2),min_df=2,max_df=.8)
    matrix=vec.fit_transform(docs);terms=vec.get_feature_names_out()
    output=[]
    for label in sorted(set(labels)):
        ix=np.where(np.array(labels)==label)[0];scores=np.asarray(matrix[ix].mean(axis=0)).ravel()
        top=[str(terms[i]) for i in scores.argsort()[::-1][:12]]
        output.append({'id':int(label),'name':' · '.join(top[:3]),'terms':top,'count':len(ix),'indices':ix.tolist()})
    return output


def fit_topics(docs,embeddings):
    from bertopic import BERTopic
    from bertopic.vectorizers import ClassTfidfTransformer
    from hdbscan import HDBSCAN
    from umap import UMAP
    candidates=[];models=[]
    for minimum in [5,8,12]:
        reducer=UMAP(n_neighbors=12,n_components=5,min_dist=0,metric='cosine',random_state=42,n_jobs=1)
        cluster=HDBSCAN(min_cluster_size=minimum,min_samples=3,metric='euclidean',cluster_selection_method='eom',prediction_data=True)
        model=BERTopic(embedding_model=None,umap_model=reducer,hdbscan_model=cluster,
            vectorizer_model=CountVectorizer(stop_words=STOP,ngram_range=(1,2),min_df=2),
            ctfidf_model=ClassTfidfTransformer(reduce_frequent_words=True),calculate_probabilities=False,verbose=False)
        labels,_=model.fit_transform(docs,embeddings)
        labels=np.array(labels);mask=labels>=0;n_topics=len(set(labels[mask]))
        silhouette=float(silhouette_score(embeddings[mask],labels[mask],metric='cosine')) if n_topics>1 and sum(mask)>n_topics else None
        row={'min_cluster_size':minimum,'topics':n_topics,'outliers':int(sum(~mask)),'outlier_fraction':float(np.mean(~mask)),'silhouette_cosine_original':silhouette}
        row['selection_score']=(silhouette or -1) if 4<=n_topics<=25 and row['outlier_fraction']<=.3 else -1
        candidates.append(row);models.append((model,labels));print('BERTopic candidate',row,flush=True)
    selected=max(range(len(candidates)),key=lambda i:candidates[i]['selection_score'])
    model,labels=models[selected]
    topics=[]
    for topic in sorted(set(labels)):
        terms=[term for term,weight in model.get_topic(int(topic))[:12]]
        topics.append({'id':int(topic),'name':'Unassigned / outliers' if topic==-1 else ' · '.join(terms[:3]),'terms':terms,'count':int(sum(labels==topic))})
    return labels,topics,{'library':'BERTopic','candidates':candidates,'selected':candidates[selected],
        'selection':'Highest original-space cosine silhouette among tested configurations with 4–25 topics and at least 70% assigned documents. Exploratory resolution/coverage constraint, not an estimated optimum.',
        'representation':'c-TF-IDF on title + abstract unigrams/bigrams; generic academic terms excluded.',
        'seed':42,'embedding':'sentence-transformers/all-MiniLM-L6-v2','reduction':'UMAP 5D for HDBSCAN; UMAP 2D for display only.','min_samples':3,'n_neighbors':12}


def run():
    papers,audit_result=audit();papers=[annotate(p) for p in papers]
    docs=[p['title']+'. '+p['abstract'] for p in papers]
    embeddings=embed()
    labels,topics,method=fit_topics(docs,embeddings)
    # Higher-level themes are independently clustered in original semantic space.
    candidates=[];assignments={}
    for k in range(5,11):
        y=AgglomerativeClustering(n_clusters=k,linkage='ward').fit_predict(embeddings)
        score=float(silhouette_score(embeddings,y,metric='cosine'))
        candidates.append({'k':k,'silhouette_cosine':score});assignments[k]=y
    k=max(candidates,key=lambda c:c['silhouette_cosine'])['k'];higher=assignments[k]
    themes=phrase_labels(docs,higher)
    for theme in themes:
        theme['label']=THEME_LABELS.get(theme['id'],theme['name'])
        theme['label_provenance']='Analyst interpretation of top phrases and representative papers; descriptive, not a ground-truth class.'
        ix=theme.pop('indices');center=embeddings[ix].mean(axis=0);sim=embeddings[ix]@center
        theme['representatives']=[papers[ix[i]]['id'] for i in sim.argsort()[::-1][:3]]
        theme['paper_ids']=[papers[i]['id'] for i in ix]
    from umap import UMAP
    coords=UMAP(n_neighbors=12,min_dist=.22,metric='cosine',random_state=42,n_jobs=1).fit_transform(embeddings)
    # Independent lexical baseline; top NMF terms retained for inspection.
    vectorizer=TfidfVectorizer(stop_words=STOP,ngram_range=(1,2),min_df=2,max_df=.8)
    tfidf=vectorizer.fit_transform(docs)
    nmf=NMF(n_components=8,random_state=42,init='nndsvda',max_iter=600)
    weights=nmf.fit_transform(tfidf);features=vectorizer.get_feature_names_out()
    nmf_topics=[{'id':i,'terms':[str(features[j]) for j in component.argsort()[::-1][:10]]} for i,component in enumerate(nmf.components_)]
    resamples=[]
    # Sensitivity to small vector perturbations is not a confidence estimate.
    for seed in [17,73]:
        noisy=l2(embeddings+np.random.default_rng(seed).normal(0,.002,embeddings.shape))
        y=AgglomerativeClustering(n_clusters=k,linkage='ward').fit_predict(noisy)
        resamples.append({'seed':seed,'adjusted_rand_index':float(adjusted_rand_score(higher,y))})
    for i,p in enumerate(papers):
        p['topic']=int(labels[i]);p['theme']=int(higher[i]);p['x']=round(float(coords[i,0]),5);p['y']=round(float(coords[i,1]),5)
        p['nmf_topic']=int(weights[i].argmax())
        # Retain page-indexed supporting passages for focused reading.
        cache=json.loads((APP/'cache/papers'/f"{p['id']}.json").read_text());evidence=[]
        if p['agentic']:
            for page_no,text in enumerate(cache['pages']):
                if re.search(r'\b(?:Limitations|Threats to Validity|Future Work)\b',text,re.I):
                    m=re.search(r'\b(?:Limitations|Threats to Validity|Future Work)\b',text,re.I)
                    excerpt=text[m.start():m.start()+1400]
                    if len(excerpt)>140:evidence.append({'page':page_no+1,'text':excerpt})
                if len(evidence)==2:break
        p['evidence']=evidence
    counts=Counter(c for p in papers for c in p['concepts'])
    keyword_counts=Counter(c for p in papers for c in p['normalized_keywords'])
    artifacts={}
    from wordcloud import WordCloud
    font=APP/'dist/assets/manrope.ttf'
    for name,subset in [('all',papers),('agentic',[p for p in papers if p['agentic']]),('security',[p for p in papers if p['agent_security']])]:
        freq=Counter(c for p in subset for c in p['normalized_keywords'])
        if freq:
            wc=WordCloud(width=1400,height=700,background_color=None,mode='RGBA',max_words=55,
                random_state=42,prefer_horizontal=1,collocations=False,font_path=str(font) if font.exists() else None,
                color_func=lambda *args,**kw:'#9f1239').generate_from_frequencies(freq)
            wc.to_file(str(APP/f'dist/assets/wordcloud-{name}.png'))
            # HTML word placement reuses this deterministic, non-overlapping layout.
            artifacts[name]=[{'text':word,'frequency':freq[word],'font_size':int(size),'y':int(position[0]),'x':int(position[1]),'vertical':orientation is not None} for (word,frequency),size,position,orientation,color in wc.layout_]
    tree=to_tree(linkage(embeddings,method='ward'))
    def serialize(node):
        return {'paper':papers[node.id]['id']} if node.is_leaf() else {'distance':round(node.dist,5),'count':node.count,'children':[serialize(node.left),serialize(node.right)]}
    research=json.loads((APP/'analysis/research.json').read_text())
    versions={name:importlib.metadata.version(name) for name in ['bertopic','sentence-transformers','scikit-learn','umap-learn','hdbscan','numpy','wordcloud']}
    output={'papers':papers,'topics':topics,'themes':themes,'concepts':dict(counts.most_common()),'keywords':dict(keyword_counts.most_common()),
      'clouds':artifacts,'method':method,'hierarchy_method':{'algorithm':'Ward agglomerative clustering on original L2-normalized embeddings; cosine silhouette used to compare cuts','selected_k':k,'candidates':candidates,'perturbation_sensitivity':resamples,'note':'Theme and topic names are top terms, not ground-truth classes. Two-dimensional proximity is illustrative. Topics are exclusive; concept tags overlap.'},
      'nmf_topics':nmf_topics,'baseline_agreement':float(adjusted_rand_score(labels,weights.argmax(axis=1))),
      'embedding':json.loads((APP/'cache/embeddings.json').read_text()),'versions':versions,'audit':{key:value for key,value in audit_result.items() if key not in ['changes','excluded']},'research':research,
      'classification':{'definition':'LLM-agent research studies systems that plan, use tools, maintain state, delegate, or act. Security papers, empirical studies, surveys, and governance discussions are included when such systems are their subject. Conventional ML, ordinary LLM classification, and other autonomous agents are separated.',
        'source':'Analyst-coded role sets in analysis/pipeline.py; automatic concept tags use documented phrase rules over titles and abstracts. Neither classification is an author claim.',
        'other_autonomous_ids':sorted(OTHER),'excluded_contextual_mentions':sorted(EXCLUDE)}}
    (APP/'dist/data/atlas.json').write_text(json.dumps(output,ensure_ascii=False,separators=(',',':')))
    (APP/'dist/data/hierarchy.json').write_text(json.dumps(serialize(tree)))
    (APP/'dist/data/research.json').write_text(json.dumps(research,ensure_ascii=False,indent=2))
    with (APP/'dist/data/topics.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Paper ID','Title','BERTopic topic','Higher theme','Agentic AI','Agentic AI security','Role','Concepts'])
        for p in papers:w.writerow([p['id'],p['title'],p['topic'],p['theme'],p['agentic'],p['agent_security'],p['security_role'],'; '.join(p['concepts'])])
    (APP/'requirements.lock.txt').write_text('\n'.join(f'{name}=={version}' for name,version in sorted(versions.items()))+'\n')
    # Standalone readable analysis, separate from the interactive interface.
    from html import escape as e
    lookup={p['id']:p for p in papers}
    def cite(id):
        p=lookup[id];return e(p["title"])
    report=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><link rel="icon" href="assets/favicon.ico" sizes="16x16 32x32 48x48 64x64"><link rel="icon" href="assets/favicon.svg" type="image/svg+xml" sizes="any"><link rel="apple-touch-icon" href="assets/apple-touch-icon.png"><title>ACSAC 2026 — Analysis report</title><script src="theme.js"></script><link rel="stylesheet" href="style.css"><main><section class="intro"><div><h1>ACSAC 2026<br><span>Research analysis</span></h1><p>Verified proceedings, agentic AI, and a research agenda · 11 December 2026</p></div><a href="index.html">Open interactive atlas</a></section>']
    report.append(f'<section class="reading"><h2>Popular concepts and source keywords</h2><p>Concepts are phrase matches in title/abstract, including contextual mentions. Each paper counts once per concept. Source keywords use printed keyword sections where available and explicitly labeled publisher fallbacks.</p><ul>')
    report.extend(f'<li>{e(term)}: {count}/{len(papers)} papers ({100*count/len(papers):.1f}%).</li>' for term,count in counts.most_common(10))
    report.append('</ul><p>Most frequent normalized source keywords: '+e('; '.join(f'{k} ({v})' for k,v in keyword_counts.most_common(10)))+'.</p><h2>Topic structure</h2>')
    report.append(f'<p>BERTopic identifies {len([t for t in topics if t["id"]>=0])} finer topics and leaves {sum(labels==-1)} outliers. Original-space cosine silhouette is {method["selected"]["silhouette_cosine_original"]:.3f}; overlap is substantial. Hierarchical Ward clustering yields {k} broader groups among tested cuts. These are exploratory partitions, not a definitive taxonomy.</p><ul>')
    report.extend(f'<li>{e(t["label"])}: {t["count"]} papers.</li>' for t in themes)
    report.append(f'</ul><h2>Agentic AI and its security</h2><p>The analyst-coded LLM-agent cohort contains {sum(p["agentic"] for p in papers)} papers; {sum(p["agent_security"] for p in papers)} address security of agents. Other autonomous/RL systems are separate. Application papers cover repair, threat intelligence, protocol exploration, and adversary emulation. Agent-security studies address authority, hostile inputs, tools, memory, evidence, and recovery. A mention of a concept is not evidence of an implemented contribution.</p>')
    s=research['sok']
    report.append(f'<h2>What Agents of Chaos contributes</h2><p>{cite(s["paper_id"])} reviews 98 sources through July 2026, with 284 atomic attacks and 660 attack–safeguard relationships. Tool/MCP attacks lead by attack count; prompt injection leads by paper coverage. Of the relationships, 382 are unassessed; only 32 of 278 assessed relationships receive strong coverage. These are SoK literature counts, not conference totals or real-world incidence estimates. See PDF pp. 6–11.</p>')
    report.append('<h2>How the current papers sharpen the gaps</h2><p>CURE already proposes claim-level recovery; its PDF limitations identify incomplete independent validation of support attribution and limited mixed-record evaluation. MnemBound separates fragment authenticity from event correctness. ESCAR restricts its claim to covered sinks and accepted code. Silence Scores as Clean and the AgentDyn replay audit show why evaluation must account for missing evidence and replay context.</p><ul>')
    report.extend(f'<li>{cite(id)}</li>' for id in ['1WFgwHNxu3FUlP2PWDhNuD','15dtGIUwQzcasc5MAf7JsB','2kzkyiRMg029el3QqjgMll','6Wxhwtd3kRatKTD570pFg7','2BsTY80KgNHkYEyQZMHhEy'])
    report.append('</ul><h2>Connection to your current research</h2><p>'+e(research['current_research']['summary'])+'</p><p>'+e(research['current_research']['testbed'])+'</p><p>'+e(research['current_research']['limitations'])+'</p></section>')
    for o in research['opportunities']:
        report.append('<section class="section reading"><h2>'+e(o['title'])+'</h2><p><strong>Question:</strong> '+e(o['question'])+'</p><p>'+e(o['why'])+'</p><p><strong>Experiment:</strong> '+e(o['experiment'])+'</p><p><strong>Baselines:</strong> '+e('; '.join(o['baselines']))+'.</p><p><strong>Metrics:</strong> '+e('; '.join(o['metrics']))+'.</p><p><strong>Limits:</strong> '+e(o['caveat'])+'</p><ul>'+''.join('<li>'+cite(id)+'</li>' for id in o['papers'])+'</ul><p>External comparators: '+', '.join(e(source["title"]) for source in research['sources'] if source['id'] in o['sources'])+'.</p></section>')
    report.append('<section class="section reading"><h2>External context and provenance</h2><p>'+e(research['external_scope'])+'</p>')
    report.extend(f'<p>{e(s["title"])} ({s["year"]}; {e(s["status"])}). {e(s["summary"])}</p>' for s in research['sources'])
    report.append('<p>Current research source: <code>'+e(research['current_research']['source'])+'</code>; sheets Research Synthesis, Dataset Fitness, and Research Audit &amp; Priorities. Repository sources: README, workflow.py, and byzentine_agent.py in travel-planning-mas. Local sources were inspected; no live model experiments were run.</p><p>Detailed configuration, library versions, scope rules, input fingerprints, and per-paper evidence are included in <a href="data/atlas.json">analysis JSON</a> and the separate Python analysis module.</p></section><footer>ACSAC Research Atlas · Source-checked research notes</footer></main></html>')
    ico_version=hashlib.sha256((APP/'dist/assets/favicon.ico').read_bytes()).hexdigest()[:12]
    apple_version=hashlib.sha256((APP/'dist/assets/apple-touch-icon.png').read_bytes()).hexdigest()[:12]
    favicon_version=hashlib.sha256((APP/'dist/assets/favicon.svg').read_bytes()).hexdigest()[:12]
    theme_version=hashlib.sha256((APP/'dist/theme.js').read_bytes()).hexdigest()[:12]
    stylesheet_version=hashlib.sha256((APP/'dist/style.css').read_bytes()).hexdigest()[:12]
    (APP/'dist/report.html').write_text(''.join(report).replace('href="style.css"',f'href="style.css?v={stylesheet_version}"').replace('src="theme.js"',f'src="theme.js?v={theme_version}"').replace('href="assets/favicon.svg"',f'href="assets/favicon.svg?v={favicon_version}"').replace('href="assets/favicon.ico"',f'href="assets/favicon.ico?v={ico_version}"').replace('href="assets/apple-touch-icon.png"',f'href="assets/apple-touch-icon.png?v={apple_version}"'))
    print(json.dumps({'papers':len(papers),'agentic':sum(p['agentic'] for p in papers),'agent_security':sum(p['agent_security'] for p in papers),'topics':topics,'themes':themes,'hierarchy':output['hierarchy_method']},indent=2),flush=True)


if __name__=='__main__':run()
