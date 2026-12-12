const {JSDOM} = require('jsdom');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const dist = path.resolve(__dirname, '../dist');
const script = fs.readFileSync(path.join(dist, 'theme.js'), 'utf8');

async function setup({saved, dark = false, blocked = false} = {}) {
  const dom = new JSDOM(fs.readFileSync(path.join(dist, 'index.html'), 'utf8'), {
    url: 'https://sakunah.com/acsac26/', runScripts: 'outside-only'
  });
  const w = dom.window;
  if (saved !== undefined) w.localStorage.setItem('atlas-theme', saved);
  if (blocked) Object.defineProperty(w, 'localStorage', {get() { throw new Error('Unavailable'); }});
  const media = {matches: dark, addEventListener(_, callback) { this.onchange = callback; }};
  w.matchMedia = () => media;
  w.eval(script);
  await new Promise(resolve => setTimeout(resolve, 0));
  function check(theme) {
    const next = theme === 'dark' ? 'light' : 'dark';
    const button = w.document.querySelector('#theme-toggle');
    assert.equal(w.document.documentElement.dataset.theme, theme);
    assert.equal(button.getAttribute('aria-label'), `Switch to ${next} theme`);
    assert.equal(button.title, `Switch to ${next} theme`);
    assert(button.querySelector(`[data-icon="${next === 'light' ? 'sun' : 'moon'}"]`));
    assert.equal(w.document.querySelector('meta[name="theme-color"]').content,
      theme === 'dark' ? '#1b1719' : '#faf9f6');
  }
  return {w, media, check, close: () => w.close()};
}

(async () => {
  for (const options of [{}, {dark: true}, {saved: 'dark'}, {saved: 'light', dark: true},
    {saved: 'invalid', dark: true}, {blocked: true, dark: true}]) {
    const t = await setup(options);
    const initial = ['light', 'dark'].includes(options.saved) ? options.saved : options.dark ? 'dark' : 'light';
    t.check(initial);
    t.w.document.querySelector('#theme-toggle svg path').dispatchEvent(new t.w.MouseEvent('click', {bubbles: true}));
    const next = initial === 'dark' ? 'light' : 'dark';
    t.check(next);
    if (!options.blocked) assert.equal(t.w.localStorage.getItem('atlas-theme'), next);
    t.media.matches = next !== 'dark'; t.media.onchange();
    t.check(next); // An OS change must not override a manual choice, even without storage.
    t.w.document.querySelector('#theme-toggle').click(); t.check(initial);
    t.close();
  }
  const t = await setup();
  t.media.matches = true; t.media.onchange(); t.check('dark');
  t.w.dispatchEvent(new t.w.StorageEvent('storage', {key: 'atlas-theme', newValue: 'light'}));
  t.check('light');
  t.w.dispatchEvent(new t.w.StorageEvent('storage', {key: 'atlas-theme', newValue: null}));
  t.check('dark');
  t.close();
  console.log('Theme checks passed: initialization, sun/moon icons, repeated toggles, saved preference, system changes, unavailable storage, cross-tab sync, and browser chrome color.');
})().catch(error => {console.error(error); process.exitCode = 1;});
