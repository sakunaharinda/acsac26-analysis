/* DOM integration checks, without launching or controlling a browser.
   Canvas metrics are stubbed; this is not visual QA. */
const {JSDOM}=require('jsdom');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const app=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(app,'dist/index.html'),'utf8');
const testURL=process.env.ATLAS_TEST_URL||'http://127.0.0.1:8891/';
const basePath=new URL(testURL).pathname;
const dom=new JSDOM(html,{url:testURL,runScripts:'outside-only',pretendToBeVisual:true});
const w=dom.window;
w.document.documentElement.dataset.theme='light';
const style=w.document.createElement('style');
style.textContent=fs.readFileSync(path.join(app,'dist/style.css'),'utf8');
w.document.head.append(style);
assert(style.sheet&&style.sheet.cssRules.length>40,'The stylesheet did not parse');
w.matchMedia=()=>({matches:false,addEventListener(){}});
w.scrollTo=()=>{};
Object.defineProperty(w.document,'fonts',{value:{ready:Promise.resolve()}});
w.HTMLCanvasElement.prototype.getContext=function(){return {font:'',measureText(text){const size=Number(this.font.match(/([\d.]+)px/)?.[1]||20);return {width:text.length*size*.56}}}};
w.fetch=async url=>{const resolved=new URL(url,w.location.href);assert(resolved.pathname.startsWith(basePath),'Fetch escaped deployment base path');const relative=resolved.pathname.slice(basePath.length);return {ok:true,status:200,json:async()=>JSON.parse(fs.readFileSync(path.join(app,'dist',relative),'utf8'))}};
let downloadedBlob;
w.URL.createObjectURL=blob=>{downloadedBlob=blob;return 'blob:atlas-selection'};
w.URL.revokeObjectURL=()=>{};
const nativeAnchorClick=w.HTMLAnchorElement.prototype.click;
w.HTMLAnchorElement.prototype.click=function(){if(!this.download)nativeAnchorClick.call(this)};
const click=selector=>{const node=w.document.querySelector(selector);assert(node,selector);node.dispatchEvent(new w.MouseEvent('click',{bubbles:true}));};
const tick=()=>new Promise(r=>setTimeout(r,15));

(async()=>{
 w.eval(fs.readFileSync(path.join(app,'dist/theme.js'),'utf8'));
 await tick();
 const source=fs.readFileSync(path.join(app,'dist/app.js'),'utf8');
 await w.eval('(async()=>{'+source+'\nwindow.__atlasTest={state,filtered,render,navigate,clearFilters};})()');
 const t=w.__atlasTest;
 const atlas=JSON.parse(fs.readFileSync(path.join(app,'dist/data/atlas.json'),'utf8'));
 assert.equal(t.filtered().length,213);
 // Invalid cluster state must recover, rather than show a "Theme NaN" chip
 // and silently exclude every paper.
 for(const key of ['theme','topic']){
  for(const value of [NaN,Infinity,-Infinity,99999,'dark','0','',undefined]){
   t.state[key]=value;t.render();
   assert.equal(t.state[key],null,`Invalid ${key} state was retained: ${String(value)}`);
   assert.equal(t.filtered().length,213,'Invalid cluster state hid the corpus');
   assert(!/\b(?:Theme|Topic)\s+(?:NaN|Infinity|undefined)/.test(w.document.querySelector('#active-filters').textContent));
  }
 }
 for(const attribute of ['data-theme-id','data-topic-id']){
  const invalid=w.document.createElement('button');w.document.body.append(invalid);
  for(const value of ['NaN','dark','',' ','Infinity','99999','0.5','0x0']){
   invalid.setAttribute(attribute,value);invalid.click();
   assert.equal(t.state.theme,null);assert.equal(t.state.topic,null);
   assert.equal(t.filtered().length,213,'Malformed cluster action changed the selection');
  }
  invalid.remove();
 }
 assert.match(w.document.querySelector('#result-count').textContent,/213 of 213/);
 // Real clicks on ordinary UI must never become semantic theme selections.
 // Color mode is stored on <html data-theme>, outside chart-filter actions.
 for(const selector of ['#search','#venue','.intro','#reset']){
  click(selector);
  assert.equal(t.filtered().length,213,`Ordinary click changed the collection: ${selector}`);
 }
 click('#theme-toggle');assert.equal(t.filtered().length,213,'Color mode changed the paper selection');
 click('#theme-toggle');assert.equal(t.filtered().length,213);
 click('#nav-toggle');assert.equal(w.document.querySelector('#nav-toggle').getAttribute('aria-expanded'),'true');
 assert.equal(t.filtered().length,213,'Navigation toggle changed filters');
 w.document.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
 assert.equal(w.document.querySelector('#nav-toggle').getAttribute('aria-expanded'),'false');
 assert(w.document.querySelector('#cloud [data-keyword="large language models"]'));
 assert.match(w.document.querySelector('#cloud [data-keyword="large language models"]').textContent,/large language models/);
 click('[data-concept="LLMs"]');assert.equal(t.filtered().length,67);
 click('[data-clear="concept"]');assert.equal(t.filtered().length,213);
 const venue=w.document.querySelector('#venue');venue.value='Main conference';venue.dispatchEvent(new w.Event('change'));assert.equal(t.filtered().length,98);
 t.clearFilters();
 w.location.hash='agentic';await tick();assert.equal(t.filtered().length,52);
 const focus=w.document.querySelector('#scope');
 click('#scope');focus.value='application';focus.dispatchEvent(new w.Event('change'));
 assert.equal(w.location.hash,'#agentic','Changing focus unexpectedly navigated away');
 assert.equal(t.filtered().length,17,'Focus did not intersect the agentic view');
 focus.value='all';focus.dispatchEvent(new w.Event('change'));
 assert.equal(t.filtered().length,52,'Clearing focus escaped the agentic cohort');
 w.location.hash='overview';await tick();assert.equal(t.filtered().length,213,'Implicit agentic scope leaked into overview');
 w.location.hash='security';await tick();assert.equal(t.filtered().length,40);
 click('#venue');venue.value='Main conference';venue.dispatchEvent(new w.Event('change'));
 assert.equal(t.filtered().length,12);
 t.clearFilters();
 w.location.hash='themes';await tick();t.clearFilters();
 assert.match(w.document.querySelector('#page-title').textContent,/ACSAC 2026 research landscape/);
 assert.equal(w.document.querySelector('a[href="#themes"], #map, #legend'),null);
 // Validate retained cluster-ID handling independently of the removed view.
 const selectCluster=(attribute,id)=>{
  const button=w.document.createElement('button');button.setAttribute(attribute,String(id));
  w.document.body.append(button);button.click();button.remove();
 };
 selectCluster('data-theme-id',0);assert.equal(t.filtered().length,22);
 click('[data-clear="theme"]');assert.equal(t.filtered().length,213);
 selectCluster('data-topic-id',0);assert.equal(t.filtered().length,43);
 click('[data-clear="topic"]');assert.equal(t.filtered().length,213);
 selectCluster('data-topic-id',-1);assert.equal(t.filtered().length,41);
 click('[data-clear="topic"]');assert.equal(t.filtered().length,213);
 w.location.hash='overview';await tick();
 click('[data-intersection="LLMs|Security evaluation"]');
 const expected=t.filtered().length;assert(expected>0&&expected<67);
 assert(t.filtered().every(p=>p.concepts.includes('LLMs')&&p.concepts.includes('Security evaluation')));
 const exportedCount=t.filtered().length;
 click('#export-filtered');assert(downloadedBlob,'Selection export was not generated');
 const csv=await new Promise((resolve,reject)=>{const reader=new w.FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsText(downloadedBlob)});
 assert.equal(csv.trim().split(/\r?\n/).length,exportedCount+1,'Export does not match the filtered paper count');
 t.clearFilters();
 const rootTheme=w.document.documentElement.dataset.theme;
 for(const selector of ['#search','#venue','#scope','#page-title','#reset']){
  click(selector);assert.equal(t.filtered().length,213,`Click affected filtering: ${selector}`);
 }
 assert.equal(w.document.documentElement.dataset.theme,rootTheme);
 // Workbook taxonomy labels must drive the cloud, filters, and exports without
 // changing the author-supplied keyword counting unit.
 w.location.hash='agentic';await tick();t.clearFilters();
 for(const label of ['Provenance','Governance']){
  const node=w.document.querySelector(`#cloud [data-category="${label}"]`);
  const expected=atlas.papers.filter(p=>p.agentic&&p.research_categories.includes(label)).length;
  assert(node,`Category missing from cloud: ${label}`);
  assert.match(node.getAttribute('aria-label'),new RegExp(`${expected} papers$`));
 }
 click('#cloud [data-category="Governance"]');
 assert.equal(t.filtered().length,24);
 assert(t.filtered().every(p=>p.agentic&&p.research_categories.includes('Governance')));
 assert(w.document.querySelector('[data-clear="category"]'));
 venue.value='Main conference';venue.dispatchEvent(new w.Event('change'));
 assert.equal(t.filtered().length,atlas.papers.filter(p=>p.agentic&&p.venue==='Main conference'&&p.research_categories.includes('Governance')).length);
 click('[data-cloudscope="agentic"][data-cloudmode="keywords"]');
 assert(w.document.querySelector('#cloud [data-keyword]'),'Source keyword mode did not restore author terms');
 click('#reset');assert.equal(t.state.category,'');assert.equal(t.filtered().length,52);
 click('[data-cloudscope="agentic"][data-cloudmode="categories"]');
 const provenance=w.document.querySelector('#cloud [data-category="Provenance"]');
 provenance.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
 assert.equal(t.filtered().length,10,'Keyboard category activation failed');
 click('#export-filtered');
 const categoryCSV=await new Promise((resolve,reject)=>{const reader=new w.FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsText(downloadedBlob)});
 assert.match(categoryCSV,/"Research categories"/);
 assert.match(categoryCSV,/Provenance/);
 t.clearFilters();w.location.hash='security';await tick();
 assert.match(w.document.querySelector('#cloud [data-category="Governance"]').getAttribute('aria-label'),/23 papers$/);
 click('#cloud [data-category="Provenance"]');assert.equal(t.filtered().length,8);
 assert(t.filtered().every(p=>p.agent_security));
 t.clearFilters();w.location.hash='overview';await tick();
 click('[data-cloudmode="categories"]');assert(w.document.querySelector('#cloud [data-category="Provenance"]'));
 click('[data-cloudmode="keywords"]');assert(w.document.querySelector('#cloud [data-keyword]'));
 // Removed site controls must stay absent on every view.
 const assertRemovedControls=()=>{
  assert.equal(w.document.querySelector('#paper-dialog'),null);
  assert.equal(w.document.querySelector('a[href="#quality"]'),null);
  assert.equal(w.document.querySelector('[data-paper], [data-paper-id], [data-copydoi], [data-auditfilter]'),null);
  assert.equal(w.document.querySelector('.paper-list, .paper-row, .paper-title, .paper-tags, .tag, .chip, .term-list, .opportunity'),null);
  assert.equal(w.document.querySelector('a[href="#papers"], a[href="#directions"], a[href="#themes"], #map, #legend'),null);
  assert(!/unclassified|research agenda|representative papers|view all papers/i.test(w.document.querySelector('#app').textContent));
  const text=w.document.querySelector('#view').textContent;
  for(const paper of atlas.papers) assert(!text.includes(paper.title),`Paper title remains visible: ${paper.title}`);
  for(const source of atlas.research.sources) assert(!text.includes(source.title),`Source paper remains visible: ${source.title}`);
  assert(!/read details|data audit|data quality/i.test(w.document.querySelector('#app').textContent));
  for(const link of w.document.querySelectorAll('#app a[href]')){
   assert(!/^https?:/i.test(link.getAttribute('href')),'An outbound source link remains');
   assert(!link.getAttribute('href').includes('audit.json'),'An audit download remains');
  }
 };
 for(const route of ['overview','agentic','security','method']){
  w.location.hash=route;await tick();assertRemovedControls();
 }
 assert.match(w.document.querySelector('#view').textContent,/BERTopic configurations/);
 assert(w.document.querySelector('#filter-section').hidden);
 for(const route of ['quality','directions','papers','themes']){
  w.location.hash=route;await tick();
  assert.match(w.document.querySelector('#page-title').textContent,/ACSAC 2026 research landscape/,'Removed route did not fall back to overview');
  assertRemovedControls();
 }
 for(const node of w.document.querySelectorAll('link[href],script[src]')){const value=node.getAttribute('href')||node.getAttribute('src');assert(new URL(value,w.location.href).pathname.startsWith(basePath),'Asset escaped deployment base path');}
 const report=new JSDOM(fs.readFileSync(path.join(app,'dist/report.html'),'utf8'));
 assert.equal(report.window.document.querySelectorAll('a[href^="http"], a[href*="audit.json"]').length,0,'Report retained source/audit links');
 const reportText=report.window.document.body.textContent;
 assert(!/unclassified|What was verified|research agenda|Connection to your current research|External comparators/i.test(reportText));
 for(const paper of atlas.papers) assert(!reportText.includes(paper.title),`Report retained paper: ${paper.title}`);
 for(const source of atlas.research.sources) assert(!reportText.includes(source.title),`Report retained source paper: ${source.title}`);
 report.window.close();
 w.location.hash='overview';await tick();t.clearFilters();
 const search=w.document.querySelector('#search');search.value='zzzz_no_such_paper';search.dispatchEvent(new w.Event('input'));await new Promise(r=>setTimeout(r,210));assert.equal(t.filtered().length,0);assert(w.document.querySelector('.empty'));
 t.clearFilters();
 search.value='  simic  ';search.dispatchEvent(new w.Event('input'));await new Promise(r=>setTimeout(r,210));
 assert.equal(t.filtered().length,1,'Search did not normalize diacritics and whitespace');
 assert.match(t.filtered()[0].title,/Automated CTI Labeling/);
 click('#reset');assert.equal(t.filtered().length,213);
 // Reset must cancel a pending search update rather than restoring stale text.
 search.value='no_such_paper';search.dispatchEvent(new w.Event('input'));click('#reset');
 await new Promise(r=>setTimeout(r,210));assert.equal(t.filtered().length,213);
 click('#theme-toggle');assert.equal(w.document.documentElement.dataset.theme,'dark');
 console.log('URL:',testURL);
 console.log('DOM checks passed: ordinary clicks, color/semantic theme separation, filter intersections, view scope, exported rows, normalized search, reset, menu state, numeric topic IDs, and absence of removed agenda, paper listings, tags, audit/detail/source controls.');
 console.log('Scope: simulated DOM only; layout, canvas typography, and real-browser accessibility were not verified.');
 w.close();
})().catch(error=>{console.error(error);process.exitCode=1;w.close()});
