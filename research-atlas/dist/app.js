const $=s=>document.querySelector(s);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct=(n,d)=>d?`${(100*n/d).toFixed(1)}%`:'—';
const colors=['var(--accent)','var(--chart2)','var(--chart3)','var(--chart4)','var(--chart5)','var(--chart6)','var(--chart7)','var(--chart8)','var(--chart9)','var(--chart10)'];
let D, page='overview',cloudMode='keywords',agentCloudMode='categories';
const state={venue:'all',scope:'all',search:'',concept:'',co_concept:'',keyword:'',category:'',theme:null,topic:null};
const pageCopy = {
 overview: ['ACSAC 2026 research landscape', 'Explore concepts, source keywords, and themes across the main conference and workshops'],
 themes: ['Topics and themes', 'Explore semantic neighborhoods and the papers that connect them'],
 agentic: ['Agentic AI', 'Architectures, capabilities, and evaluations in the LLM-agent research cohort'],
 security: ['Agentic AI security', 'Threats, trust boundaries, and safeguards in the agent-security cohort'],
 method: ['Analysis methods', 'Counting rules, model configuration, and the limits of the analysis']
};
function tally(ps,key){const c=new Map();ps.forEach(p=>new Set(p[key]||[]).forEach(k=>c.set(k,(c.get(k)||0)+1)));return [...c].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));}
function scopeMatches(p, scope) {
  if (scope === 'agentic') return p.agentic;
  if (scope === 'security') return p.agent_security;
  if (scope === 'application') return ['Agents for cybersecurity', 'Both'].includes(p.security_role);
  if (scope === 'other') return p.agent_kind === 'Other autonomous systems';
  return true;
}
function viewScope() {
  if (page === 'agentic') return 'agentic';
  if (page === 'security') return 'security';
  return 'all';
}
function normalizeSearch(value) {
  return String(value).normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[-\u2010-\u2015]/g, ' ').toLowerCase().replace(/\s+/g, ' ').trim();
}
function validClusterId(value, clusters) {
  return Number.isSafeInteger(value) && clusters.some(cluster => cluster.id === value);
}
function sanitizeClusterFilters() {
  for (const [key, clusters] of [['theme', D.themes], ['topic', D.topics]]) {
    if (state[key] !== null && !validClusterId(state[key], clusters)) state[key] = null;
  }
}
function toggleCluster(key, raw, clusters) {
  if (!/^-?\d+$/.test(raw)) return;
  const id = Number(raw);
  if (validClusterId(id, clusters)) state[key] = state[key] === id ? null : id;
}
function filtered() {
  sanitizeClusterFilters();
  const words = normalizeSearch(state.search).split(' ').filter(Boolean);
  return D.papers.filter(p => {
    if (state.venue !== 'all' && p.venue !== state.venue) return false;
    if (!scopeMatches(p, state.scope) || !scopeMatches(p, viewScope())) return false;
    if (words.length) {
      const haystack = normalizeSearch([p.title, p.abstract, ...p.authors,
        ...p.keywords, ...p.normalized_keywords, ...p.concepts, ...p.research_categories].join(' '));
      if (!words.every(word => haystack.includes(word))) return false;
    }
    return (!state.concept || p.concepts.includes(state.concept)) &&
      (!state.co_concept || p.concepts.includes(state.co_concept)) &&
      (!state.keyword || p.normalized_keywords.includes(state.keyword)) &&
      (!state.category || p.research_categories.includes(state.category)) &&
      (state.theme === null || p.theme === state.theme) &&
      (state.topic === null || p.topic === state.topic);
  });
}

function bars(rows, denominator, attribute='concept', limit=12) {
  if (!rows.length) return empty();
  const maximum = Math.max(...rows.map(row => row[1]), 1);
  return `<div class="bars">${rows.slice(0, limit).map(([label, n, value=label]) => {
    const selected = attribute === 'concept' ? state.concept === value :
      attribute === 'keyword' ? state.keyword === value :
      attribute === 'category' ? state.category === value :
      attribute === 'topic-id' ? state.topic === Number(value) : false;
    return `<button class="bar" ${attribute ? `data-${attribute}="${esc(value)}"` : ''}
      aria-pressed="${selected}" title="${esc(label)}: ${n} papers (${pct(n, denominator)})">
      <span class="bar-label">${esc(label)}</span><span class="bar-track">
      <span class="bar-fill" style="width:${100*n/maximum}%"></span></span>
      <span class="bar-value">${n}</span></button>`;
  }).join('')}</div>`;
}

function empty(){return '<div class="empty"><h2>No papers match these filters.</h2><p>Try a broader collection or clear the selected term.</p><button class="button secondary" data-reset>Clear filters</button></div>';}

function panel(title,description,body,extra=''){return `<section class="panel"><div class="panel-top"><div><h2>${title}</h2><p class="caption">${description}</p></div>${extra}</div>${body}</section>`;}
function metric(n,label){return `<span><strong>${n}</strong>${label}</span>`;}
function researchCloud(ps, title) {
  const categories = agentCloudMode === 'categories';
  const covered = ps.filter(p=>p.research_categories.length).length;
  return panel(title, categories
    ? `${covered} of ${ps.length} selected papers match workbook categories. Categories overlap.`
    : 'Author-supplied source keywords, normalized for aliases.',
    `<div class="tabs"><button data-cloudmode="categories" data-cloudscope="agentic" aria-pressed="${categories}">Research categories</button><button data-cloudmode="keywords" data-cloudscope="agentic" aria-pressed="${!categories}">Source keywords</button></div><div class="cloud" id="cloud" role="group" aria-label="${categories?'Research category':'Source keyword'} cloud"></div><p class="caption">${categories?'Labels indicate discussion in titles and abstracts, including comparisons and limitations; they do not imply an implemented defense.':'Each paper counts once per keyword.'} Select a phrase to filter the analysis.</p>`);
}
function overview(ps){const c=tally(ps,'concepts');const keywordCount=ps.filter(p=>p.keywords.length).length;return `<div class="grid">${panel('Concept coverage','Distinct papers mentioning each concept in title or abstract. Topics overlap.',bars(c,ps.length),`<span class="count-badge">${ps.length} papers</span>`)}${panel(cloudMode==='categories'?'Agentic research categories':cloudMode==='concepts'?'Concept coverage':'Source keywords',cloudMode==='categories'?'Workbook categories apply only to LLM-agent work in the current selection. Categories overlap.':cloudMode==='concepts'?'Title/abstract concept coverage in the current selection. Concepts overlap.':`${keywordCount} papers supply source keywords. Phrases stay together; each paper counts once.`,`<div class="tabs"><button data-cloudmode="keywords" aria-pressed="${cloudMode==='keywords'}">Source keywords</button><button data-cloudmode="concepts" aria-pressed="${cloudMode==='concepts'}">Concepts</button><button data-cloudmode="categories" aria-pressed="${cloudMode==='categories'}">Agentic categories</button></div><div class="cloud" id="cloud" role="group" aria-label="Clickable phrase cloud"></div><p class="caption">Select a phrase to filter the analysis. Size represents paper coverage.</p><details><summary style="font-size:14px">Exact frequencies</summary>${bars(tally(ps,cloudMode==='keywords'?'normalized_keywords':cloudMode==='categories'?'research_categories':'concepts'),ps.length,cloudMode==='keywords'?'keyword':cloudMode==='categories'?'category':'concept',20)}</details>`)}</div>
 <div class="insights"><article class="insight"><h3>One collection, two settings</h3><p>${ps.filter(p=>p.venue==='Main conference').length} main-conference and ${ps.filter(p=>p.venue==='Workshops').length} workshop papers in this selection. Venue filters keep comparisons explicit.</p></article><article class="insight"><h3>Agents are a research focus</h3><p>${ps.filter(p=>p.agentic).length} papers address LLM-agent systems; ${ps.filter(p=>p.agent_security).length} study their security. These are analyst-coded research scopes.</p></article><article class="insight"><h3>Coverage is not impact</h3><p>Paper frequency measures attention in these proceedings. It does not establish attack prevalence, research quality, or a trend over time.</p></article></div>
 <section class="section"><div class="section-head"><div><h2>Concept co-occurrence</h2><p class="caption">Pairwise concept co-occurrence within the current selection. Select a cell to inspect the intersection.</p></div></div><div class="grid">${panel('Shared questions','Each cell counts papers mentioning both concepts. Diagonal cells count concept coverage.','<div id="cooccurrence"></div>')}${panel('Across the two collections','Coverage within each venue, so their different collection sizes remain visible.',venueComparison(ps,c.slice(0,7)))}</div></section>`;}
function venueComparison(ps,rows){const mains=ps.filter(p=>p.venue==='Main conference'),works=ps.filter(p=>p.venue==='Workshops');return `<div class="table-wrap"><table class="matrix"><thead><tr><th>Concept</th><th>Main (${mains.length})</th><th>Workshops (${works.length})</th></tr></thead><tbody>${rows.map(([c])=>{const a=mains.filter(p=>p.concepts.includes(c)).length,b=works.filter(p=>p.concepts.includes(c)).length;return `<tr><td><button class="theme-title" data-concept="${esc(c)}">${esc(c)}</button></td><td>${a} · ${pct(a,mains.length)}</td><td>${b} · ${pct(b,works.length)}</td></tr>`}).join('')}</tbody></table></div>`;}
function themes(ps){return `<div class="notice"><strong>An exploratory map.</strong> Neighboring dots have similar title/abstract embeddings. Clusters are analytical groupings; the low separation scores reflect overlapping research. ${D.topics.find(t=>t.id===-1)?.count||0} papers remain BERTopic outliers in the complete collection.</div><div class="grid">${panel('Semantic map','One dot per paper. Color shows its higher-level theme.','<svg class="map" id="map" viewBox="0 0 700 450" role="group" aria-label="Semantic similarity map"></svg><div class="legend" id="legend"></div>')}${panel('BERTopic neighborhoods','BERTopic: sentence embeddings, UMAP, HDBSCAN, and c-TF-IDF.',bars(D.topics.map(t=>[String(t.id),ps.filter(p=>p.topic===t.id).length]).filter(r=>r[1]).sort((a,b)=>b[1]-a[1]).map(([id,n])=>[D.topics.find(t=>t.id==id).name,n,Number(id)]),ps.length,'topic-id',16))}</div>
 <section class="section"><div class="section-head"><div><h2>Higher-level themes</h2><p class="caption">${D.themes.length} groups from Ward hierarchical clustering of the original embeddings. Labels summarize the research in each group.</p></div><a class="mini-link" href="data/hierarchy.json" download>Download full hierarchy</a></div><div class="theme-list">${D.themes.filter(t=>ps.some(p=>p.theme===t.id)).map(t=>`<article class="theme-item"><h3><button class="theme-title" data-theme-id="${t.id}">${esc(t.label||t.name)}</button><span class="count-badge">${ps.filter(p=>p.theme===t.id).length} papers</span></h3></article>`).join('')}</div></section>`;}
function agentic(ps){const applications=ps.filter(p=>['Agents for cybersecurity','Both'].includes(p.security_role)),security=ps.filter(p=>p.agent_security);return `<div class="metric-line">${metric(ps.length,'LLM-agent research papers')}${metric(applications.length,'agents for cybersecurity; includes overlap')}${metric(security.length,'security of agents; includes overlap')}${metric(ps.filter(p=>p.venue==='Main conference').length,'in the main conference')}</div><div class="notice"><strong>Scope matters.</strong> Includes empirical studies, architectures, surveys, and governance work whose subject is an LLM-agent system. A passing mention of agents does not qualify. Conventional autonomous/RL systems have a separate focus filter.</div><div class="grid">${panel('Research categories','Workbook scope, profiling basis, and output categories. Title/abstract coverage; categories overlap.',bars(tally(ps,'research_categories'),ps.length,'category'))}${researchCloud(ps,'Agentic AI topics')}</div><section class="section prose-split"><div class="reading"><h2>From answering to acting</h2><p>The papers study agents that plan, call tools, use persistent state, execute code, or delegate. Those capabilities make workflow structure, task success, and effects in the environment useful units of analysis.</p><h3>Agents doing security work</h3><p>Examples include vulnerability repair, protocol exploration, adversary emulation, threat intelligence, and constrained penetration testing. Their evaluation asks whether the task was completed and whether the resulting evidence can be independently checked.</p><h3>Securing the agents themselves</h3><p>Other papers make the agent, its authority, its memory, or its dependencies the object of protection. Some span both roles: a security agent also needs trustworthy tools and safe action boundaries.</p><h3>Read the evaluation boundary</h3><p>Separate proposed designs from measured systems, simulations from deployments, and a successful tool call from a correct task result. A work-in-progress result can motivate an experiment without establishing general effectiveness.</p></div><aside class="aside"><h3>Useful comparison dimensions</h3><ul class="list"><li>Single agent, orchestrated team, or delegated third party?</li><li>Read-only advice or state-changing actions?</li><li>Ephemeral context or persistent memory?</li><li>Tool-backed evidence or model-authored claims?</li><li>Fixed benchmark or realistic changing environment?</li><li>Security, utility, cost, and human review measured together?</li></ul></aside></section>`;}
function security(ps){const r=D.research,s=r.sok;return `<div class="metric-line">${metric(ps.length,'papers on security of LLM agents')}${metric(ps.filter(p=>p.security_role==='Both').length,'also apply agents to cybersecurity')}${metric(ps.filter(p=>p.concepts.includes('Provenance & evidence')).length,'mention provenance or causal evidence')}${metric(ps.filter(p=>p.concepts.includes('Recovery & revocation')).length,'mention recovery or revocation')}</div><div class="grid">${panel('Security research categories','Workbook categories in the selected agent-security cohort. Counts describe research coverage, not attack incidence.',bars(tally(ps,'research_categories'),ps.length,'category'))}${researchCloud(ps,'Agent-security topics')}</div>
 <section class="section"><div class="section-head"><div><h2>Wider agent-security literature</h2><p class="caption">A separate literature corpus, with a July 2026 cutoff. These are the SoK’s counts, not counts from the current filters.</p></div></div><div class="grid">${panel('Eight causal attack classes','Atomic attacks among 284 records from 98 sources. Paper coverage is a different counting unit.',`<div class="bars">${s.classes.map(c=>`<div class="bar" style="cursor:default"><span>${esc(c.name)}</span><span class="bar-track"><span class="bar-fill" style="width:${100*c.attacks/70}%"></span></span><span class="bar-value">${c.attacks}</span></div>`).join('')}</div><p class="caption" style="margin-top:16px">${esc(s.interpretation)}</p>`)}${panel('Safeguard evaluation coverage','660 explicit attack–safeguard relationships in the SoK.',`<div class="metric-line">${metric(s.not_assessed,'relationships not evaluated')}${metric(pct(s.assessed,s.relationships),'directly assessed')}</div><div class="bars">${[['Strong',s.strong],['Partial',s.partial],['Limited',s.limited]].map(([label,n])=>`<div class="bar" style="cursor:default"><span>${label} coverage</span><span class="bar-track"><span class="bar-fill" style="width:${100*n/s.assessed}%"></span></span><span class="bar-value">${n}</span></div>`).join('')}</div><p class="caption" style="margin-top:16px">Among 278 assessed relationships: ${pct(s.strong,s.assessed)} strong, ${pct(s.partial,s.assessed)} partial, ${pct(s.limited,s.assessed)} limited. These evidence grades do not estimate real-world defense success.</p>`)}</div></section>
 <section class="section"><h2>What the conference adds to the research questions</h2><div class="theme-list">${[
 ['Evidence can be authentic and still mislead','Provenance, independent corroboration, and semantic correctness are separate properties. Test what a defense assumes about its evidence.'],
 ['Approval needs an enforcement point','Compare request authorization with the actual committed effect, including unsupported code and uncovered sinks.'],
 ['Recovery deserves its own ground truth','Removing a source or propagating a label does not automatically preserve independently supported knowledge or benign utility.'],
 ['Scoring requires trustworthy observations','A missing violation record is not evidence of a clean run. Independent replay and trace-conditioned reconstruction answer different questions.']
 ].map(([title,text])=>`<article class="theme-item"><h3>${title}</h3><p class="caption">${text}</p></article>`).join('')}</div></section>`;}
function method(){const m=D.method,h=D.hierarchy_method;return `<div class="prose-split"><div class="reading"><h2>Four kinds of evidence</h2><p><strong>Source facts:</strong> titles, authors, abstracts, and attributed keywords checked against local documents.</p><p><strong>Concept tags:</strong> explicit phrase rules applied to title and abstract. They measure textual coverage and can include background or limitations; they are not adjudicated claims of a paper's contribution.</p><p><strong>Scope and role:</strong> analyst-coded agentic AI and agent-security cohorts, separating LLM-agent research, other autonomous systems, and contextual mentions.</p><p><strong>Clusters:</strong> exploratory similarity groups, not ground-truth research categories. Keyword aliases normalize variants while source strings remain in the verified CSV.</p><h3>Workbook research categories</h3><p>Agentic work is labeled using the research workbook’s scope (Governance, Provenance), profiling basis, and output or enforcement categories. “Both” expands to its component labels. Rules match source-checked titles and abstracts, including comparisons and limitations. Categories overlap; unmatched work remains unclassified. Labels describe coverage, not implemented mechanisms or effectiveness. Factual verification alone is not treated as provenance.</p><h3>Counting rules</h3><p>Each paper contributes at most once per keyword or concept. Concept counts overlap. Venue comparisons use each venue's selected-paper count as denominator. No temporal growth or citation-impact inference is made from a single proceedings collection.</p><h3>Semantic embeddings</h3><p>Titles and abstracts are embedded locally with <code>${esc(D.embedding.model)}</code>. Longer documents are split into ${D.embedding.chunk_tokens}-token chunks with a ${D.embedding.stride_tokens}-token stride, averaged, and normalized. Keywords and legacy tags do not feed the embeddings.</p><h3>Finer topics</h3><p>${esc(m.selection)} ${esc(m.representation)} Unassigned papers remain outliers.</p><h3>Higher-level themes</h3><p>${esc(h.algorithm)}. Cuts from 5 to 10 groups were compared; ${h.selected_k} was selected. Top terms and central papers support interpretive theme labels.</p><h3>Validation and limitations</h3><p>Silhouette is measured on original embeddings, not on the plotted map. Small-vector perturbation ARIs test sensitivity, not statistical confidence. An eight-topic NMF model supplies an independent lexical view; its adjusted Rand agreement with BERTopic is ${D.baseline_agreement.toFixed(3)}. Different partitions can reflect different, valid organizing axes.</p><p>${esc(D.classification.definition)}</p></div><aside class="aside"><h3>BERTopic configurations</h3><div class="table-wrap"><table class="matrix"><thead><tr><th>Min. size</th><th>Topics</th><th>Outliers</th><th>Silhouette</th></tr></thead><tbody>${m.candidates.map(c=>`<tr><td>${c.min_cluster_size}${c.min_cluster_size===m.selected.min_cluster_size?' · selected':''}</td><td>${c.topics}</td><td>${c.outliers}</td><td>${c.silhouette_cosine_original?.toFixed(3)||'—'}</td></tr>`).join('')}</tbody></table></div><h3>Hierarchy sensitivity</h3><ul class="list">${h.perturbation_sensitivity.map(s=>`<li>Seed ${s.seed}: ARI ${s.adjusted_rand_index.toFixed(3)} under small vector perturbations.</li>`).join('')}</ul><h3>Recorded library versions</h3><ul class="list">${Object.entries(D.versions).map(([n,v])=>`<li>${esc(n)} ${esc(v)}</li>`).join('')}</ul><h3>Reproduce locally</h3><p class="caption">Run the separate analysis module from the proceedings directory:</p><code>.venv/bin/python research-atlas/analysis/pipeline.py</code><p class="caption" style="margin-top:16px">First use downloads an open embedding model. Subsequent runs use the local text and embedding caches.</p><div class="button-row"><a class="button secondary" href="data/atlas.json" download>Analysis JSON</a><a class="button secondary" href="data/hierarchy.json" download>Hierarchy JSON</a></div><h3>Method reference</h3><p class="caption">BERTopic best practices</p></aside></div><section class="section"><h2>Independent lexical baseline</h2><div class="theme-list">${D.nmf_topics.map(t=>`<article class="theme-item"><h3>${esc(t.terms.slice(0,3).join(' · '))}</h3><p class="caption">${esc(t.terms.join(', '))}</p></article>`).join('')}</div></section>`;}
function drawCloud(ps){const el=$('#cloud');if(!el)return;const mode=page==='overview'?cloudMode:agentCloudMode,key=mode==='categories'?'research_categories':mode==='concepts'?'concepts':'normalized_keywords',rows=tally(ps,key).slice(0,45);if(!rows.length){el.innerHTML=`<p class="caption">${key==='research_categories'?'No workbook categories match this selection.':'No supplied terms in this selection.'}</p>`;return;}const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d'),boxes=[],placed=[],max=rows[0][1];const W=1400,H=700;
 for(const [word,n] of rows){let size=22+62*Math.sqrt(n/max);size=Math.min(size,760/(Math.max(word.length,5)*.56));let box;for(let shrink=0;shrink<3&&!box;shrink++){ctx.font=`600 ${size}px Manrope`;const width=ctx.measureText(word).width+22,height=size*1.25;for(let k=0;k<1800;k++){const angle=k*.29,radius=5*Math.sqrt(k),x=W/2+Math.cos(angle)*radius*2.5-width/2,y=H/2+Math.sin(angle)*radius*1.35-height/2;if(x<10||y<8||x+width>W-10||y+height>H-8)continue;const b={x,y,w:width,h:height};if(!boxes.some(a=>b.x<a.x+a.w&&b.x+b.w>a.x&&b.y<a.y+a.h&&b.y+b.h>a.y)){box=b;break;}}if(!box)size*=.8;}if(box){boxes.push(box);placed.push({...box,word,n,size});}}
 el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" aria-label="Phrases sized by number of papers">${placed.map((p,i)=>`<text x="${(p.x+11).toFixed(1)}" y="${(p.y+p.size).toFixed(1)}" style="font-size:${p.size}px;font-weight:${i<3?600:400};color:${i<3?"var(--accent)":"var(--body)"}" role="button" tabindex="0" data-${key==='research_categories'?'category':key==='concepts'?'concept':'keyword'}="${esc(p.word)}" aria-label="${esc(p.word)}, ${p.n} papers"><title>${esc(p.word)}: ${p.n} papers (${pct(p.n,ps.length)})</title>${esc(p.word)}</text>`).join('')}</svg>`;}
function drawMap(ps){const svg=$('#map');if(!svg)return;const xs=D.papers.map(p=>p.x),ys=D.papers.map(p=>p.y),minX=Math.min(...xs),minY=Math.min(...ys),rangeX=Math.max(...xs)-minX||1,rangeY=Math.max(...ys)-minY||1;svg.innerHTML=ps.map(p=>`<circle cx="${35+(p.x-minX)/rangeX*630}" cy="${30+(p.y-minY)/rangeY*380}" r="4.5" fill="${colors[p.theme%colors.length]}" aria-label="${esc(D.themes.find(t=>t.id===p.theme)?.label||'Research theme')}"><title>${esc(D.themes.find(t=>t.id===p.theme)?.label||'Theme '+p.theme)}</title></circle>`).join('');$('#legend').innerHTML=D.themes.filter(t=>ps.some(p=>p.theme===t.id)).map(t=>`<button data-theme-id="${t.id}"><span class="swatch" style="background:${colors[t.id%colors.length]}"></span>${esc(t.label||t.name)}</button>`).join('');}
function drawCooccurrence(ps) {
  const el = $('#cooccurrence');
  if (!el) return;
  const rows = tally(ps, 'concepts').slice(0, 8);
  if (!rows.length) { el.innerHTML = '<p class="caption">No concepts in this selection</p>'; return; }
  const labels = rows.map(row => row[0]);
  const maximum = rows[0][1];
  const short = {'Security evaluation':'Evaluation', 'Vulnerability discovery':'Vulnerabilities',
    'Agentic systems':'Agentic', 'Access control & authorization':'Access control',
    'Healthcare & biology':'Healthcare', 'Hardware & execution isolation':'Hardware',
    'Provenance & evidence':'Evidence', 'Memory & retrieval':'Memory',
    'Multi-agent coordination':'Multi-agent', 'Skills & supply chains':'Supply chains'};
  el.innerHTML = `<div class="table-wrap"><table class="heatmap matrix">
    <caption class="sr-only">Papers mentioning both row and column concepts</caption>
    <thead><tr><th scope="col">Concept</th>${labels.map(label=>`<th scope="col"><abbr title="${esc(label)}">${esc(short[label] || label)}</abbr></th>`).join('')}</tr></thead>
    <tbody>${labels.map(a=>`<tr><th scope="row">${esc(a)}</th>${labels.map(b=>{
      const n = ps.filter(p=>p.concepts.includes(a) && p.concepts.includes(b)).length;
      return `<td><button data-intersection="${esc(a+'|'+b)}"
        style="--intensity:${Math.round(5 + 23*n/maximum)}%"
        aria-label="${esc(a)} and ${esc(b)}: ${n} papers">${n}</button></td>`;
    }).join('')}</tr>`).join('')}</tbody></table></div>`;
}

function activeFilters() {
  return Object.entries(state).filter(([key, value]) => value !== null && value !== '' &&
    value !== 'all' && !['search', 'venue', 'scope'].includes(key)).map(([key, value]) => {
    const label = key === 'theme' ? D.themes.find(t=>t.id===value)?.label || `Theme ${value}` :
      key === 'topic' ? D.topics.find(t=>t.id===value)?.name || `Topic ${value}` :
      value;
    return `<button class="filter-clear" data-clear="${key}" aria-label="Clear ${esc(label)}">${esc(label)}
      <span aria-hidden="true">×</span></button>`;
  }).join('');
}

function render(){const ps=filtered(),copy=pageCopy[page]||pageCopy.overview;$('#page-title').innerHTML=copy[0];$('#page-description').textContent=copy[1];document.title=`${page==='overview'?'Explore':page.replace(/^./,c=>c.toUpperCase())} · ACSAC Research Atlas`;$('#filter-section').hidden=page==='method';$('#venue').value=state.venue;$('#scope').value=state.scope;$('#scope option[value=all]').textContent=viewScope()==='all'?'All research':'All in this view';$('#result-count').textContent=`${ps.length} of ${D.papers.length} papers · ${pct(ps.length,D.papers.length)} of the collection${viewScope()==='agentic'?' · Agentic AI view':viewScope()==='security'?' · Agent-security view':''}`;$('#active-filters').innerHTML=activeFilters();$('#nav').querySelectorAll('a').forEach(a=>{if(a.hash==='#'+page)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});const views={overview,themes,agentic,security,method};$('#view').innerHTML=(views[page]||overview)(ps);drawCloud(ps);drawMap(ps);drawCooccurrence(ps);}
function clearFilters() {
  clearTimeout(searchTimer);
  Object.assign(state,{venue:'all',scope:'all',search:'',concept:'',co_concept:'',keyword:'',category:'',theme:null,topic:null});
  $('#search').value='';
  render();
}

function navigate() {
  const next = location.hash.slice(1) || 'overview';
  if (next === 'main') { $('#main').focus(); return; }
  page = pageCopy[next] ? next : 'overview';
  render();
  window.scrollTo({top:0,behavior:'instant'});
}

function downloadSelection(){const ps=filtered(),keys=['Title','Authors','Venue','DOI','Role','Source keywords','Concepts','Research categories'];const cell=v=>'"'+String(v).replaceAll('"','""')+'"';const lines=[keys,...ps.map(p=>[p.title,p.authors.join('; '),p.venue,p.doi,p.security_role,p.keywords.join('; '),p.concepts.join('; '),p.research_categories.join('; ')])];const blob=new Blob(['\ufeff'+lines.map(r=>r.map(cell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='acsac-selection.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
document.addEventListener('click',async e=>{const b=e.target.closest('[data-concept],[data-keyword],[data-category],[data-theme-id],[data-topic-id],[data-clear],[data-cloudmode],[data-reset],[data-intersection]');if(!b)return;
 if('reset'in b.dataset){clearFilters();return;}
 if(b.dataset.cloudmode){if(b.dataset.cloudscope==='agentic')agentCloudMode=b.dataset.cloudmode;else cloudMode=b.dataset.cloudmode;render();return;}
 if(b.dataset.concept)state.concept=state.concept===b.dataset.concept?'':b.dataset.concept;
 if(b.dataset.category&&D.research_taxonomy.categories.some(c=>c.label===b.dataset.category))state.category=state.category===b.dataset.category?'':b.dataset.category;
 if(b.dataset.keyword)state.keyword=state.keyword===b.dataset.keyword?'':b.dataset.keyword;
 if(b.dataset.themeId!==undefined)toggleCluster('theme',b.dataset.themeId,D.themes);
 if(b.dataset.topicId!==undefined)toggleCluster('topic',b.dataset.topicId,D.topics);
 if(b.dataset.clear)state[b.dataset.clear]=['theme','topic'].includes(b.dataset.clear)?null:'';
 if(b.dataset.intersection){const [a,c]=b.dataset.intersection.split('|');state.concept=a;state.co_concept=c;}render();
});
document.addEventListener('keydown',e=>{if((e.key==='Enter'||e.key===' ')&&e.target.matches('svg [role=button]')){e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}));}});
function closeNavigation() {
  $('.header').removeAttribute('data-nav-open');
  $('#nav-toggle').setAttribute('aria-expanded', 'false');
  $('#nav-toggle').setAttribute('aria-label', 'Open navigation');
}
$('#nav-toggle').addEventListener('click', () => {
  const open = $('#nav-toggle').getAttribute('aria-expanded') !== 'true';
  $('.header').setAttribute('data-nav-open', String(open));
  $('#nav-toggle').setAttribute('aria-expanded', String(open));
  $('#nav-toggle').setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
});
$('#nav').addEventListener('click', event => {
  const link = event.target.closest('a');
  if (!link) return;
  closeNavigation();
  if (link.hash === location.hash) { render(); }
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && $('#nav-toggle').getAttribute('aria-expanded') === 'true') {
    closeNavigation();
    $('#nav-toggle').focus();
  }
});
$('#venue').addEventListener('change',e=>{state.venue=e.target.value;render()});$('#scope').addEventListener('change',e=>{state.scope=e.target.value;render()});let searchTimer;$('#search').addEventListener('input',e=>{state.search=e.target.value;clearTimeout(searchTimer);searchTimer=setTimeout(()=>{render()},180)});$('#reset').addEventListener('click',clearFilters);$('#export-filtered').addEventListener('click',downloadSelection);window.addEventListener('hashchange',()=>{if(D)navigate()});
try{const response=await fetch('data/atlas.json?v=da69f169b13b');if(!response.ok)throw Error('Analysis data returned '+response.status);D=await response.json();await document.fonts.ready;$('#loading').hidden=true;$('#app').hidden=false;navigate();}catch(e){$('#loading').innerHTML=`<h1>Research data could not load</h1><p>Check your connection and reload the page.</p><button class="button" onclick="location.reload()">Reload</button>`;}
