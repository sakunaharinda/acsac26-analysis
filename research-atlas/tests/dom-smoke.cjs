/* DOM integration checks, without launching or controlling a browser.
   Canvas metrics and dialog methods are stubbed; this is not visual QA. */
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
w.matchMedia=()=>({matches:false,addEventListener(){}});
w.scrollTo=()=>{};
Object.defineProperty(w.document,'fonts',{value:{ready:Promise.resolve()}});
w.HTMLCanvasElement.prototype.getContext=function(){return {font:'',measureText(text){const size=Number(this.font.match(/([\d.]+)px/)?.[1]||20);return {width:text.length*size*.56}}}};
w.HTMLDialogElement.prototype.showModal=function(){this.open=true};
w.HTMLDialogElement.prototype.close=function(){this.open=false};
w.fetch=async url=>{const resolved=new URL(url,w.location.href);assert(resolved.pathname.startsWith(basePath),'Fetch escaped deployment base path');const relative=resolved.pathname.slice(basePath.length);return {ok:true,status:200,json:async()=>JSON.parse(fs.readFileSync(path.join(app,'dist',relative),'utf8'))}};
const click=selector=>{const node=w.document.querySelector(selector);assert(node,selector);node.dispatchEvent(new w.MouseEvent('click',{bubbles:true}));};
const tick=()=>new Promise(r=>setTimeout(r,15));

(async()=>{
 const source=fs.readFileSync(path.join(app,'dist/app.js'),'utf8');
 await w.eval('(async()=>{'+source+'\nwindow.__atlasTest={state,filtered,render,navigate,clearFilters};})()');
 const t=w.__atlasTest;
 assert.equal(t.filtered().length,213);
 assert.match(w.document.querySelector('#result-count').textContent,/213 of 213/);
 assert(w.document.querySelector('#cloud [data-keyword="large language models"]'));
 assert.match(w.document.querySelector('#cloud [data-keyword="large language models"]').textContent,/large language models/);
 click('[data-concept="LLMs"]');assert.equal(t.filtered().length,67);
 click('[data-clear="concept"]');assert.equal(t.filtered().length,213);
 const venue=w.document.querySelector('#venue');venue.value='Main conference';venue.dispatchEvent(new w.Event('change'));assert.equal(t.filtered().length,98);
 t.clearFilters();
 w.location.hash='agentic';await tick();assert.equal(t.filtered().length,52);
 w.location.hash='security';await tick();assert.equal(t.filtered().length,40);
 w.location.hash='themes';await tick();t.clearFilters();
 assert.equal(w.document.querySelectorAll('#map circle').length,213);
 click('[data-theme="0"]');assert.equal(t.filtered().length,22);assert(w.document.querySelector('[data-clear="theme"]'));
 click('[data-clear="theme"]');assert.equal(t.filtered().length,213);
 w.location.hash='overview';await tick();
 click('[data-intersection="LLMs|Security evaluation"]');
 const expected=t.filtered().length;assert(expected>0&&expected<67);
 assert(t.filtered().every(p=>p.concepts.includes('LLMs')&&p.concepts.includes('Security evaluation')));
 t.clearFilters();
 const paperId='5YfwnbtPhvQsWAmDAj3JQL';
 // Paper dialogs also work from evidence links outside the visible paper list.
 w.location.hash='security';await tick();click(`[data-paper="${paperId}"]`);
 assert(w.document.querySelector('#paper-dialog').open);
 assert.match(w.document.querySelector('#paper-dialog-title').textContent,/Agents of Chaos/);
 const sourceURL=w.document.querySelector('#paper-detail .button[href]').getAttribute('href');
 assert(sourceURL.startsWith(new URL(testURL).hostname==='127.0.0.1'?'/source-pdfs/':'https://doi.org/'));
 for(const node of w.document.querySelectorAll('link[href],script[src]')){const value=node.getAttribute('href')||node.getAttribute('src');assert(new URL(value,w.location.href).pathname.startsWith(basePath),'Asset escaped deployment base path');}
 click('#close-dialog');assert(!w.document.querySelector('#paper-dialog').open);
 w.location.hash='directions';await tick();assert.equal(w.document.querySelectorAll('.opportunity').length,6);
 assert(w.document.querySelector('#filter-section').hidden);
 w.location.hash='quality';await tick();await tick();assert.match(w.document.querySelector('#audit-rows').textContent,/Mar Llambí-Morillas/);
 w.location.hash='method';await tick();assert.match(w.document.querySelector('#view').textContent,/BERTopic configurations/);
 w.location.hash='papers';await tick();t.clearFilters();
 const search=w.document.querySelector('#search');search.value='zzzz_no_such_paper';search.dispatchEvent(new w.Event('input'));await new Promise(r=>setTimeout(r,210));assert.equal(t.filtered().length,0);assert(w.document.querySelector('.empty'));
 t.clearFilters();click('[data-next]');assert.match(w.document.querySelector('.pagination').textContent,/16–30 of 213/);
 click('#theme-toggle');assert.equal(w.document.documentElement.dataset.theme,'dark');
 console.log('URL:',testURL);
 console.log('DOM checks passed: filters, intersections, cohorts, map, zero-ID chips, dialogs, six directions, audit, methods, empty states, pagination, theme.');
 console.log('Scope: simulated DOM only; layout, canvas typography, and real-browser accessibility were not verified.');
 w.close();
})().catch(error=>{console.error(error);process.exitCode=1;w.close()});
